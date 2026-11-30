"""Apply the two infrastructure patches on the Mac. Fails loudly if anchors are missing."""
import shutil
from pathlib import Path

# ---------- Patch 1: SDK bridge reader limit (asyncio 64KB -> 64MB) ----------
bridge = Path.home() / "AgencyBench/.venv/lib/python3.11/site-packages/sii_agent_sdk/bridge.py"
src = bridge.read_text()
if "limit=67108864" in src:
    print("PATCH1 already applied")
else:
    backup = bridge.with_suffix(".py.orig")
    if not backup.exists():
        shutil.copy2(bridge, backup)
    old = """            self.process = await asyncio.create_subprocess_exec(
                node_path,
                str(self._bridge_path),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, **self.options.env},
            )"""
    new = """            self.process = await asyncio.create_subprocess_exec(
                node_path,
                str(self._bridge_path),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, **self.options.env},
                limit=67108864,
            )"""
    assert old in src, "PATCH1 anchor not found in bridge.py"
    bridge.write_text(src.replace(old, new, 1))
    print("PATCH1 applied: bridge.py create_subprocess_exec now passes limit=67108864 (backup bridge.py.orig)")

# ---------- Patch 2: plan extractor scans all JSON blocks, prefers one with files ----------
ev = Path.home() / "AgencyBench/AgencyBench-v2/Game/scenario1/eval_task.py"
src = ev.read_text()
if "_iter_json_blocks" in src:
    print("PATCH2 already applied")
else:
    backup = ev.with_name("eval_task.py.bak-pre-extractor")
    if not backup.exists():
        shutil.copy2(ev, backup)
    old_fn = '''    json_block = _find_json_block(stripped)
    if not json_block:
        raise ValueError(f"Failed to locate JSON plan in assistant response: {stripped[:200]}")

    try:
        return json.loads(json_block)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON plan: {exc}") from exc'''
    new_fn = '''    first_parsed = None
    first_error = None
    for block in _iter_json_blocks(stripped):
        try:
            parsed = json.loads(block)
        except json.JSONDecodeError as exc:
            if first_error is None:
                first_error = exc
            continue
        if isinstance(parsed, dict) and isinstance(parsed.get("files"), list) and parsed["files"]:
            return parsed
        if first_parsed is None:
            first_parsed = parsed
    if first_parsed is not None:
        return first_parsed
    if first_error is not None:
        raise ValueError(f"Invalid JSON plan: {first_error}") from first_error
    raise ValueError(f"Failed to locate JSON plan in assistant response: {stripped[:200]}")'''
    assert old_fn in src, "PATCH2 anchor (extract body) not found in eval_task.py"
    src = src.replace(old_fn, new_fn, 1)

    anchor = "def _find_json_block(text: str) -> Optional[str]:"
    helper = '''def _iter_json_blocks(text: str):
    """Yield candidate JSON blocks: fenced ```json blocks first, then every
    balanced top-level {...} block in order of appearance."""
    for match in re.finditer(r"```json\\s*(\\{.*?\\})\\s*```", text, flags=re.DOTALL):
        yield match.group(1)

    start = text.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escape = False
        for index in range(start, len(text)):
            char = text[index]

            if in_string:
                if escape:
                    escape = False
                    continue
                if char == "\\\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue

            if char == '"':
                in_string = True
                continue

            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    yield text[start : index + 1]
                    break

        start = text.find("{", start + 1)


'''
    assert anchor in src, "PATCH2 anchor (_find_json_block def) not found"
    src = src.replace(anchor, helper + anchor, 1)
    ev.write_text(src)
    print("PATCH2 applied: extract_generation_plan scans all JSON blocks, prefers a dict with a non-empty 'files' list (backup eval_task.py.bak-pre-extractor)")

print("ALL PATCHES DONE")
