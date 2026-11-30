import asyncio, json, sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import eval_task as et


def load_text(meta, subtask, att_idx):
    d = json.load(open(meta))
    return d["subtasks"][subtask]["attempts"][att_idx].get("assistant_text") or ""


# A1: run 4 subtask1 attempt 1 — the exact response that died in production
t = load_text("/tmp/ptest/run4_meta.json", "subtask1", 0)
plan = et.extract_generation_plan(t)
files = plan.get("files") or []
print("A1 run4 S1att1 files:", [(f.get("path"), len(f.get("content") or "")) for f in files])
out = Path("/tmp/ptest/plan_out")
et.apply_plan_to_workspace(plan, out)
print("A1 applied, workspace now holds:", sorted(p.name for p in out.iterdir()))

# A2: run 1 subtask1 attempt 1 — a response the ORIGINAL extractor handled fine
t2 = load_text("/tmp/ptest/run1_meta.json", "subtask1", 0)
plan2 = et.extract_generation_plan(t2)
print("A2 run1 S1att1 files:", [f.get("path") for f in (plan2.get("files") or [])])

# A3: garbage input must still raise, exactly as before
try:
    et.extract_generation_plan("no json here at all")
    print("A3 FAIL: garbage did not raise")
except ValueError as e:
    print("A3 garbage raises ValueError as before:", str(e)[:60])


# B: asyncio stream limit — the bridge-death mechanism and its fix
async def read_line(with_limit):
    kw = dict(stdout=asyncio.subprocess.PIPE)
    if with_limit:
        kw["limit"] = 67108864
    p = await asyncio.create_subprocess_exec(
        sys.executable, "-c", 'print("x" * 1000000)', **kw
    )
    try:
        line = await p.stdout.readline()
        return f"read {len(line)} chars OK"
    except ValueError as e:
        return f"ValueError: {e}"
    finally:
        await p.wait()


print("B default limit, 1MB line:", asyncio.run(read_line(False)))
print("B patched limit, 1MB line:", asyncio.run(read_line(True)))
print("VERIFY DONE")
