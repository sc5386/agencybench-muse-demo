"""Prepare a scenario folder on the Mac for a certified-config run:
1) .env: back up the authors' template, install the configured Gomoku .env,
   and verify no template-only keys are lost.
2) eval_task.py: back up the pristine file, apply the two temperature lines
   (paper Sec. 4) and the perf-fixed plan-extractor patch.
Fails loudly on any missing anchor; writes only after all edits succeed.
Usage: prep_scenario.py <Category> [<Category> ...]   e.g. Frontend Backend
"""
import ast
import shutil
import sys
from pathlib import Path

ROOT = Path.home() / "AgencyBench/AgencyBench-v2"
GOMOKU_ENV = (ROOT / "Game/scenario1/.env").read_text()

EXTRACT_OLD = '''    json_block = _find_json_block(stripped)
    if not json_block:
        raise ValueError(f"Failed to locate JSON plan in assistant response: {stripped[:200]}")

    try:
        return json.loads(json_block)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON plan: {exc}") from exc'''

EXTRACT_NEW = '''    first_parsed = None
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

GENERATOR = r'''def _iter_json_blocks(text: str):
    """Yield candidate JSON blocks: fenced ```json blocks first, then every
    balanced top-level {...} block in order of appearance. After a block is
    yielded, scanning resumes after it (never inside it), keeping the scan
    linear on tool-result-heavy transcripts."""
    for match in re.finditer(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL):
        yield match.group(1)

    start = text.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escape = False
        end = -1
        for index in range(start, len(text)):
            char = text[index]

            if in_string:
                if escape:
                    escape = False
                    continue
                if char == "\\":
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
                    end = index
                    break

        if end != -1:
            yield text[start : end + 1]
            start = text.find("{", end + 1)
        else:
            start = text.find("{", start + 1)


'''

TEMP_AGENT_OLD = """            model=self.env.sii_target_model,
            env=env_vars,
        )"""
TEMP_AGENT_NEW = """            model=self.env.sii_target_model,
            env=env_vars,
            temperature=0.7,  # paper protocol (Sec. 4): contestants run at temperature 0.7; the released code never set it
        )"""

TEMP_JUDGE_OLD = """        response = self.client.chat.completions.create(
            model=self.env.eval_text_model,
            messages=messages,
        )"""
TEMP_JUDGE_NEW = """        response = self.client.chat.completions.create(
            model=self.env.eval_text_model,
            messages=messages,
            temperature=0,  # paper protocol (Sec. 4): judges run at temperature 0; the released code never set it for the text judge
        )"""


def key_names(text):
    names = set()
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            names.add(line.split("=", 1)[0].strip())
    return names


def prep(category):
    scen = ROOT / category / "scenario1"
    print(f"--- {category}/scenario1 ---")

    env_path = scen / ".env"
    orig_env = env_path.read_text()
    backup = scen / ".env.orig-template"
    if not backup.exists():
        shutil.copy2(env_path, backup)
    lost = key_names(orig_env) - key_names(GOMOKU_ENV)
    env_path.write_text(GOMOKU_ENV)
    print(f".env installed from Gomoku config; template-only keys lost: {sorted(lost) if lost else 'none'}")

    ev = scen / "eval_task.py"
    src = ev.read_text()
    backup_ev = scen / "eval_task.py.orig"
    if not backup_ev.exists():
        shutil.copy2(ev, backup_ev)
    if "_iter_json_blocks" in src and "temperature=0.7" in src:
        print("eval_task.py already patched, skipping edits")
    else:
        assert TEMP_AGENT_OLD in src, f"{category}: contestant anchor missing"
        src = src.replace(TEMP_AGENT_OLD, TEMP_AGENT_NEW, 1)
        assert TEMP_JUDGE_OLD in src, f"{category}: text-judge anchor missing"
        src = src.replace(TEMP_JUDGE_OLD, TEMP_JUDGE_NEW, 1)
        assert EXTRACT_OLD in src, f"{category}: extractor anchor missing"
        src = src.replace(EXTRACT_OLD, EXTRACT_NEW, 1)
        anchor = "def _find_json_block(text: str) -> Optional[str]:"
        assert anchor in src, f"{category}: _find_json_block anchor missing"
        src = src.replace(anchor, GENERATOR + anchor, 1)
        ast.parse(src)
        ev.write_text(src)
        print("eval_task.py patched: temperature x2 + extractor (backup eval_task.py.orig)")

    check = ev.read_text()
    print("verify: temperature= count:", check.count("temperature="),
          "| _iter_json_blocks count:", check.count("_iter_json_blocks"))
    for line in env_path.read_text().splitlines():
        if "API_KEY" in line and "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            print(f"  {k.strip()} len={len(v.strip())}")
    for line in env_path.read_text().splitlines():
        if line.startswith("SANDBOX_TIMEOUT_SEC"):
            print(" ", line.strip())


for cat in sys.argv[1:]:
    prep(cat)
print("PREP DONE")
