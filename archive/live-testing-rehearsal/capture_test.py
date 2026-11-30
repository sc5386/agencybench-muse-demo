import asyncio, sys, time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import eval_task as et

env_data = et.load_env_file(Path(".env"))
cfg = et.EnvConfig.from_env(env_data)
cfg.inject_defaults()
desc = et.read_json(Path("description.json"))
rubric = desc.get("subtask4", "")


async def one(label, ws, evalout, att):
    collector = et.ArtifactCollector(cfg.sandbox_base_url, cfg.target_model_name, timeout_sec=20)
    t0 = time.time()
    try:
        bundle = await collector.collect("subtask4", att, Path(ws), Path(evalout), rubric)
        dt = time.time() - t0
        shots = [p.name for p in bundle.screenshot_paths]
        errs = bundle.metadata.get("errors")
        print(f"RESULT {label}: {dt:.1f}s screenshots={shots} errors={errs}", flush=True)
    except Exception as e:
        dt = time.time() - t0
        print(f"RESULT {label}: {dt:.1f}s EXCEPTION {type(e).__name__}: {e}", flush=True)


async def main():
    await one("RUN1_APP", sys.argv[1], "/tmp/captest/eval_run1", 91)
    await one("RUN3_APP", sys.argv[2], "/tmp/captest/eval_run3", 92)


asyncio.run(main())
