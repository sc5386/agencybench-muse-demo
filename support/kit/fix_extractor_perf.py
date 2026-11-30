"""Replace _iter_json_blocks with a version that skips past yielded blocks
(the naive per-position rescan is O(n^2) on tool-result-heavy transcripts)."""
import re
from pathlib import Path

ev = Path.home() / "AgencyBench/AgencyBench-v2/Game/scenario1/eval_task.py"
src = ev.read_text()

new_fn = r'''def _iter_json_blocks(text: str):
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

pattern = r"def _iter_json_blocks\(text: str\):.*?\n\n\ndef _find_json_block"
assert re.search(pattern, src, flags=re.DOTALL), "generator block not found"
src = re.sub(
    pattern,
    lambda m: new_fn + "\n\n\ndef _find_json_block",
    src,
    count=1,
    flags=re.DOTALL,
)
ev.write_text(src)
import ast

ast.parse(src)
print("EXTRACTOR PERF FIX APPLIED + SYNTAX OK")
