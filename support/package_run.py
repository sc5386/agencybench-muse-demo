import html
import json
import pathlib
import shutil
import sys

run_dir = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
meta = json.loads((run_dir / "meta_eval.json").read_text())
shutil.copy2(run_dir / "meta_eval.json", out / "meta_eval.json")
raw = out / "raw"
if raw.exists():
    shutil.rmtree(raw)
shutil.copytree(run_dir, raw)

# Final playable app: last subtask's latest attempt workspace containing index.html
play_src = None
for key in sorted(meta["subtasks"], reverse=True):
    ws = run_dir / key / "workspace"
    if ws.exists():
        for att in sorted(ws.iterdir(), reverse=True):
            if (att / "index.html").exists():
                play_src = att
                break
    if play_src:
        break
if play_src:
    dst = out / "play"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(play_src, dst)

shots_dir = out / "screenshots"
shots_dir.mkdir(exist_ok=True)
sections = ""
passed_total = 0
for key in sorted(meta["subtasks"]):
    st = meta["subtasks"][key]
    rows = ""
    st_pass = False
    for att in st["attempts"]:
        tr = att.get("text_result") or {}
        vr = att.get("vision_result") or {}
        ok = bool(tr.get("passed")) and bool(vr.get("passed"))
        st_pass = st_pass or ok
        imgs = ""
        for j, shot in enumerate((att.get("artifacts") or {}).get("screenshots") or []):
            sp = pathlib.Path(shot)
            if sp.exists():
                name = "%s-a%s-%d-%s" % (key, att.get("attempt_index"), j, sp.name)
                shutil.copy2(sp, shots_dir / name)
                imgs += '<img src="screenshots/%s" style="max-width:100%%;border:1px solid #ddd;border-radius:8px">' % name
        rows += ("<h4>Attempt %s - text %s / vision %s - %s</h4>%s"
                 "<p><b>Text judge:</b> %s</p><p><b>Vision judge:</b> %s</p>") % (
            att.get("attempt_index"), tr.get("score"), vr.get("score"),
            "PASSED" if ok else "not passed", imgs,
            html.escape(str(tr.get("reason") or ""))[:600],
            html.escape(str(vr.get("reason") or ""))[:600])
    passed_total += 1 if st_pass else 0
    sections += "<section><h3>%s - %s</h3>%s</section>" % (
        html.escape(key), "PASS" if st_pass else "FAIL", rows)

doc = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Gomoku run report</title>
<style>body{font-family:-apple-system,system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#1a1a2e}
section{border:1px solid #e3e6ee;border-radius:12px;padding:16px;margin:14px 0}h4{margin:10px 0 4px}</style></head>
<body><h2>AgencyBench Gomoku - run report</h2>
<p><b>%d / %d subtasks passed.</b> Raw scores: <a href="meta_eval.json">meta_eval.json</a> -
Finished game: <a href="play/index.html">play/index.html</a></p>%s</body></html>""" % (
    passed_total, len(meta["subtasks"]), sections)
(out / "report.html").write_text(doc)
print("packaged:", out)
