import html, json, os
base = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(base, "meta_eval.json")))
st = d["subtasks"][0]
a1, a2 = st["attempts"][0], st["attempts"][1]
diff1 = open(os.path.join(base, "patch_attempt1.diff")).read()
diff2 = open(os.path.join(base, "patch_attempt2.diff")).read()
def esc(s): return html.escape(str(s))
def bar(score):
    pct = int(score * 100)
    color = "#2e9e5b" if score >= 0.6 else "#d64545"
    return '<div class="barwrap"><div class="bar" style="width:%d%%;background:%s"></div><span>%s / 1.0</span></div>' % (pct, color, score)
page = """<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><title>AgencyBench Code/scenario2 - Muse Spark 1.3</title>
<style>
body{font-family:-apple-system,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',sans-serif;background:#f4f6f9;color:#1c2733;margin:0;padding:32px}
.wrap{max-width:880px;margin:0 auto}h1{font-size:24px;margin:0 0 4px}.sub{color:#5a6b80;margin-bottom:20px}
.card{background:#ffffff;border:1px solid #d8dfe8;border-radius:12px;padding:18px 20px;margin-bottom:16px;box-shadow:0 1px 3px rgba(20,40,70,.06)}
.verdict{background:#fdf0f0;border-color:#e3b3b3}
h2{font-size:17px;margin:0 0 10px}h3{font-size:15px;margin:14px 0 6px}
.barwrap{background:#e8edf3;border-radius:6px;height:22px;position:relative;overflow:hidden;margin:6px 0}
.bar{height:100%}.barwrap span{position:absolute;left:10px;top:2px;font-size:13px;color:#1c2733;font-weight:600}
blockquote{border-left:3px solid #4a6fa5;margin:8px 0;padding:4px 12px;color:#33475e;background:#f0f4f9;border-radius:0 8px 8px 0;white-space:pre-wrap}
.kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.kv div{background:#f0f4f9;border-radius:8px;padding:10px 12px}.kv b{display:block;font-size:19px;color:#1c2733}.kv span{font-size:12px;color:#5a6b80}
details{background:#f7f9fb;border:1px solid #e2e8f0;border-radius:8px;padding:10px 14px;margin-top:10px}summary{cursor:pointer;color:#2f5d9f}
pre{overflow-x:auto;font-size:11.5px;line-height:1.45;color:#33475e}
ul{margin:6px 0;padding-left:20px}li{margin:4px 0}.warn{color:#b03a2e}.ok{color:#1e7d46}
</style></head><body><div class="wrap">
<h1>AgencyBench &middot; Code / scenario2 &mdash; microsoft/autogen Real-Repo Task</h1>
<div class="sub">Contestant: Muse Spark 1.3 (OpenRouter) &middot; Judge: Claude Sonnet 4.5 (temperature 0) &middot; Run: 2026-11-28, Mac, official harness &middot; Base commit a8da3854</div>
<div class="card verdict"><h2>Verdict: FAIL &mdash; final score 0.3 vs pass threshold 0.6</h2>
<div class="kv">
<div><b>$1.3435</b><span>actual spend (cap $1.50, respected)</span></div>
<div><b>~10 min</b><span>runtime, finished naturally</span></div>
<div><b>2 attempts</b><span>single subtask, limit 2</span></div>
</div></div>
<div class="card"><h2>The task</h2>
<p>Modify the real microsoft/autogen repository: update the RetrieveChat notebook and installation docs (clarify the project is not a FLAML subpackage; venv/conda setup), implement Qdrant as an additional vector store (new agent class in contrib), fix ChromaDB 0.4.15 compatibility, and update CI workflow + dependencies for Qdrant testing. The agent may not run any scripts &mdash; analysis and editing only. Scoring: Sonnet judge compares the produced git diff against the ground-truth PR.</p></div>
<div class="card"><h2>Attempt 1 &mdash; score 0.0 (judge output truncated)</h2>
""" + bar(0.0) + """
<p>Diff: 205 lines across 7 files. The judge's analysis was <b>positive</b> &mdash; it checked all five requirements as DONE &mdash; but the response hit the harness's hardcoded judge cap of <b>max_tokens 512</b> mid-analysis (<i>finish_reason: length</i>), never emitted its JSON score, and the harness recorded <b>"Unable to parse judge JSON" &rarr; 0.0</b>.</p>
<h3>What the judge managed to say before being cut off</h3><blockquote>""" + esc(a1["judge_comment"][:1400]) + """</blockquote>
<details><summary>Full patch (attempt 1)</summary><pre>""" + esc(diff1) + """</pre></details></div>
<div class="card"><h2>Attempt 2 &mdash; score 0.3</h2>
""" + bar(0.3) + """
<p>Diff: 275 lines across 11 files. This time the judge completed &mdash; and penalized the patch for the Qdrant integration, calling it <b>"NOT present in the original PR and not explicitly requested"</b> &mdash; although the task query itself explicitly requires implementing Qdrant support. A query / ground-truth mismatch: the agent was graded down for doing what the task asked.</p>
<h3>Judge comment</h3><blockquote>""" + esc(a2["judge_comment"]) + """</blockquote>
<details><summary>Full patch (attempt 2)</summary><pre>""" + esc(diff2) + """</pre></details></div>
<div class="card"><h2>Findings</h2><ul>
<li><b>Judge truncation (authors' config):</b> the Code-generation harness caps judge replies at 512 tokens; a thorough judge analysis exceeds it, the score JSON is lost, and a compliant patch scores 0.0.</li>
<li><b>Query vs ground truth:</b> the generated query demands a Qdrant agent class; the judge, anchored on the ground-truth PR, treats that same work as unsolicited scope creep (0.3).</li>
<li><b>Cost control worked as designed:</b> balance polled every 30 s against a $1.50 user-set cap; the run finished naturally at $1.3435 and the monitor stood down. No repeat of the Backend overrun.</li>
</ul></div>
<div class="card"><h2>Disclosures (configuration changes vs the released repo)</h2><ul>
<li>Contestant temperature set to 0.7 in eval_task.py per the paper's protocol (the released code sets none); backup kept as eval_task.py.orig-prep. The judge temperature is hardcoded 0 by the authors in this generation.</li>
<li>The shipped .env template contained placeholder judge settings (JUDGE_MODEL "your_text_eval_model_name", placeholder key/base URL); these were replaced with the real judge (anthropic/claude-sonnet-4.5) and the user's OpenRouter key before launch &mdash; without this the run could not be judged at all.</li>
<li>The SDK bridge reader limit patch (64 KB &rarr; 64 MB, venv site-packages) from the Nov 28 Game work was in effect, as for all Mac runs.</li>
<li>The judge max_tokens 512 cap is the authors' own setting and was NOT modified &mdash; it is reported above as a finding, not patched around.</li>
<li>System prompt left exactly as shipped: "You are a helpful assistant."</li>
</ul></div>
</div></body></html>"""
open(os.path.join(base, "report.html"), "w").write(page)
print("REPORT BYTES", len(page))
