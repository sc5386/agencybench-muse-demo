# Local patches to the authors' harness — full disclosure list

All patches are config/infrastructure only. No scoring logic, rubric, prompt, or
judge code is touched anywhere. Originals are kept beside each patched file.

## Mac (applied 2026-11-28, verified)

Scenario: `~/AgencyBench/AgencyBench-v2/Game/scenario1/`

1. **Temperature (paper §4 protocol)** — `eval_task.py` (backup: `eval_task.py.orig`)
   - Line ~555: `temperature=0.7` in `SiiAgentOptions` (contestant; the released
     code never set it, so the field was omitted and the provider default applied).
   - Line ~1037: `temperature=0` in `OpenRouterTextEvaluator` (text judge; the
     vision judge already hardcoded 0 in the authors' code).

2. **Plan extractor robustness** — `eval_task.py` (backup: `eval_task.py.bak-pre-extractor`)
   - `extract_generation_plan` + new `_iter_json_blocks`: the original grabbed
     the FIRST JSON block in the agent's response and treated it as the plan;
     when the response led with a tool-result object, the real plan (written by
     the agent into `output.json`) was missed and the attempt was discarded as
     "Plan JSON must contain a non-empty 'files' list" (run 2 S2 att1, run 4 S1 att1).
   - Patched version scans all candidate blocks and returns the first that
     parses to a dict with a non-empty `files` list; if none qualifies it falls
     back to the original behavior and error messages exactly.
   - Verified on the production inputs: run 4's discarded S1 att1 response now
     yields its real plan (index.html, styles.css, app.js) and applies cleanly;
     run 1's well-formed response yields the identical plan as before; garbage
     input still raises the original error. (First version of the scanner was
     O(n²) on tool-result-heavy transcripts; fixed to skip past yielded blocks —
     extraction of the 37k-char production response now takes <0.1s.)

3. **SDK bridge reader limit** — `~/AgencyBench/.venv/lib/python3.11/site-packages/sii_agent_sdk/bridge.py`
   (backup: `bridge.py.orig`)
   - `create_subprocess_exec(..., limit=67108864)`: asyncio's default stream
     limit is 64KB per line; a single bridge event longer than that killed the
     SDK reader (`Separator is found, but chunk is longer than limit` →
     BridgeConnectionError; run 4 died in subtask 3 this way — the subsequent
     "Bridge exited with code -9" was the SDK's own close() killing the bridge
     during teardown).
   - Verified in miniature: a 1MB single line raises ValueError at the default
     limit and reads fine at the patched limit.
   - NOTE: this patch lives in the venv's site-packages; reinstalling the SDK
     wipes it. Re-apply with `apply_infra_patches.py` (idempotent).

Patch scripts (idempotent, fail loudly on missing anchors):
`apply_infra_patches.py`, `fix_extractor_perf.py`, verification in
`verify_infra_patches.py` — all in this kit folder.

## Frontend + Backend (Mac, applied 2026-11-28, verified)

Scenario prep for both used `prep_scenario.py`: the configured Gomoku `.env`
was installed (the authors' template backed up as `.env.orig-template`; no
template-only keys lost).

4. **Frontend/scenario1** — same harness generation as Game: temperature ×2
   and the plan-extractor patch applied cleanly (pristine file 2,006 lines vs
   Gomoku's 2,017). The SDK bridge-limit patch above applies globally.

5. **Backend/scenario1** — a different harness generation (1,288 lines; one
   persistent `SDKAgentSession` for the whole scenario; no plan extractor, no
   LLM judge — deterministic rubric checks only; no sandbox use):
   - Temperature: `temperature=0.7` added at BOTH `SiiAgentOptions` sites.
   - **Compatibility fix (required to run at all):** the released code passes
     `enable_data_upload=False` at 3 sites, a kwarg the installed
     `sii-agent-sdk` 0.1.5 rejects; session init crashed and the first launch
     auto-scored every attempt 0 in ~20 s at ~$0 (invalid output archived as
     `~/agencybench-archive/backend1-invalid-sdk-kwarg.tar.gz`). The 3 kwargs
     were removed — compatibility only, no behavior change (0.1.5 has no such
     feature; nothing is uploaded either way). No scoring logic touched.

6. **Code/scenario2** — prepped 2026-11-28 ~17:08 ET, NOT yet run (launch
   gated on the user's hard-cap choice; balance $3.7509 frozen). Another
   harness generation (677 lines): clones microsoft/autogen once, attempts
   checkout different commits; one session for the single subtask (attempts
   ≤ 2); the agent is forbidden from running scripts; scoring is an LLM
   judge (evaluator.j2 + direct OpenRouter call, Sonnet 4.5) on the git
   diff, pass threshold 0.6 as shipped in its template.
   - Temperature: `temperature=0.7` added at the single contestant
     `SiiAgentOptions` site (backup `eval_task.py.orig-prep`). The judge's
     temperature is already hardcoded 0 as shipped — no patch needed.
   - No plan extractor in this generation (it produces a git diff) — the
     extractor patch does not apply; the SDK bridge.py reader-limit patch
     in the shared Mac venv does.
   - .env: configured .env installed from Game/scenario1's (template backed
     up as `.env.orig-template`, template-only keys preserved). The shipped
     template's judge slots were placeholders (`JUDGE_MODEL=
     your_text_eval_model_name`, a 28-char JUDGE_API_KEY, a placeholder
     base URL) — replaced with the real judge config (Sonnet 4.5, the
     user's key, https://openrouter.ai/api/v1). `EnvConfig.from_env` load
     verified at $0 (contestant meta/muse-spark-1.3, attempts 2,
     threshold 0.6, max_turns 1000).

## Desktop (PENDING — apply at the Sunday pre-check)

The Windows machine needs the same three patches before Monday's live run:
temperature ×2 in its `eval_task.py`, the extractor patch, and the SDK
`bridge.py` limit (its venv has the same sii_agent_sdk 0.1.5). Its
`SANDBOX_TIMEOUT_SEC` stays at the authors' 20 (the 60s experiment was
reverted on the Mac at the user's direction on 2026-11-28).

## Code/scenario2 prep (2026-11-28, Mac)
- Harness generation: 677-line repo-task variant (clones microsoft/autogen once; attempts checkout commits; single persistent session; Sonnet judge via direct OpenRouter call with authors' hardcoded temperature 0 and max_tokens 512; pass threshold 0.6 from the scenario template).
- Temperature: contestant `temperature=0.7` added to the single SiiAgentOptions construction in `_ensure_session` (backup `eval_task.py.orig-prep`). Judge side needed no patch (hardcoded 0).
- .env: installed from the configured Game/scenario1 .env, template-only keys preserved (SUBTASK_ATTEMPT_LIMIT=2, JUDGE_SCORE_THRESHOLD=0.6, TARGET_REPO_URL, REPO_CLONE_RETRIES). The template's judge slots were placeholders (JUDGE_MODEL "your_text_eval_model_name", JUDGE_API_KEY len 28, base URL placeholder) — replaced with anthropic/claude-sonnet-4.5, the real key, and https://openrouter.ai/api/v1. EnvConfig load verified before launch.
- Run: user-approved with a $1.50 hard cap; balance-polled every 30 s by a monitor with auto-kill (never triggered). Result: FAIL, final 0.3 (attempt 1: 0.0 via judge 512-token truncation; attempt 2: 0.3). Spend $1.3435.
- Post-hoc re-judge (2026-11-28, user-approved, $0.0658): both saved patches re-judged with the identical stored judge prompts and the authors' parsing code, only max_tokens 512 -> 2048. Attempt 1: 0.2 (completed verdict: patch misses the ground-truth PR's OpenAI v1 documentation thrust — the truncated 512 analysis had only completed the query-compliance step). Attempt 2: 0.3, identical to the original call. Official record unchanged (final 0.3, FAIL). Artifacts: judge_result_2048.json in each attempt folder on the Mac; copies in the kit as judge_result_2048_attempt{1,2}.json.

## Code/scenario6 prep + run (2026-11-28, Mac)
- Harness generation: 812-line loss-scored variant (task29). NO LLM judge — the evaluator reads workspace/subtask*_result.json and compares training loss to SUBTASK_LOSS_THRESHOLDS; `max_tokens` does not occur in its eval_task.py (the 512 judge cap exists only in the Code scenario2/3 generation).
- Temperature: `temperature=0.7` inserted in the single SiiAgentOptions construction inside `_build_options` (backup `eval_task.py.orig-prep`).
- .env: template was all placeholders (model/key/base/username); installed from the configured Game/scenario1 profile, template-only keys kept (SUBTASK_ATTEMPT_LIMIT=2, SUBTASK_LOSS_THRESHOLDS=1e-7,1e-5,1e-7,1e-9,1e-11), OPENAI_API_KEY/BASE_URL aliases set to the real values. EnvConfig load verified before launch.
- Run: user-approved replacement for the archived Code/scenario2 run, hard cap $2.00 (user-set), balance-polled every 30 s with auto-kill (never triggered). Result: PASS first attempt — final_score 10, best_loss 6.33e-12 vs the 1e-7 target; recovered equation params[0]*sin(t) + params[1]*v**3 + params[2]*v + params[3]*x + params[4]*t*x (driven damped oscillator with cubic damping). Spend $0.1049, ~2 min.

## MCP/scenario2 + Research/scenario4 (2026-11-28 evening, Mac)
- User-approved pair under ONE combined hard cap of $2.00 (balance-polled every 30 s from the shared baseline, auto-kill armed; combined spend $0.3729, neither run was cut).
- MCP/scenario2 (task26 generation): temperature=0.7 in _build_options (backup eval_task.py.orig-prep); .env installed from the configured Game profile (template was all placeholders; the GITHUB_* template keys are dead config — eval_task.py never references them). Result: 5/5 PASS, all first attempts, programmatic workspace validators, $0.1740. One bridge exit mid-run; the harness restarted the session; no subtask was affected.
- Research/scenario4 (task21 generation): temperature=0.7 in _ensure_session SiiAgentOptions (backup kept); .env installed the same way. Result: both artifacts delivered first attempt (10/10 each) BUT scenario final_score 0 — the content rubric recall of ResearchSystem_ChatVsAgent.json was 0.0 (covered points: none) against the 0.5 full-score mark. Both scoring layers are reported as recorded.
- Reports built ON THE MAC with the kit build_report_canonical.py (build_mcp2 / build_res4 profiles); copies live in ~/AgencyBench-latest-reports/ alongside each run deliverables.

## Research/scenario4 rubric re-judge (2026-11-28 evening, user-approved)
- The official run's rubric judge never ran: eval_task.py line 540 hardcodes --judge_model "gzy/claude-4-sonnet" (an authors'-internal identifier, invalid on OpenRouter); all 16 coverage calls failed HTTP 400 and were recorded as not covered → recall 0.0 → final_score 0.
- Re-judge (user-approved, ~$0.1073 actual): the authors' own ResearcherBench rubric script + rubric.json, the identical produced artifact as model_file, ONLY the judge model changed to anthropic/claude-sonnet-4.5. Result: recall 0.2105 (weighted 4/19; covered: Chat/Agent framework distinction w2, tool use w1, action execution w1) → the harness formula round(10 × recall/0.5) gives 4/10. Output kept at workspace/results_2_rejudge/ (original results_2 untouched); meta_eval.json unchanged — the official record remains 0.
- Per the user's instruction the Research scenario4 HTML report was corrected to present both numbers labeled (official 0 / corrected 4/10) with the mechanism disclosed. No other report was changed (the Code scenario2 report stays as the user ordered earlier).

## Report format change (2026-11-29, user order)
The "Comparability & deviations" section was removed from all six scenario reports and from both report builders (build_report_canonical.py page() and the AgencyBenchDemo fork build_full_report.py); each report now carries a Run stats panel (duration / measured cost / tokens) under its KPIs. Token figures are summed from the bridge session logs (.sii/conversation_logs, per-call usage with duplicate log records removed); Backend, whose harness generation keeps no bridge log, uses its OpenRouter activity record (272 requests, 45.7M prompt / 355K completion). Rebuilds of the four canonical profiles after this change verified: no Comparability string, stats present, shared CSS unchanged (md5 a3dcd3c42cc9).

Correction (2026-11-29): the Backend run stats originally stated this harness generation keeps no bridge session log. Wrong - the log exists; the Backend eval_task.py pins the session cwd to the scenario folder (line 371), so .sii/conversation_logs sits at the scenario root. Backend tokens corrected to the bridge-log sum (273 calls, 46,341,360 total), which matches the OpenRouter activity record.

Rerun (2026-11-29): Research/scenario4 re-run at the users request under a .00 hard cap (actual zsh.5436). Before launch, the rubric judge model string in eval_task.py line 540 was corrected in place from the invalid gzy/claude-4-sonnet to anthropic/claude-sonnet-4.5 (backup eval_task.py.bak-judgefix), so the run scored itself: artifacts 10/10 + 10/10, rubric recall 0.2632 (weighted 5/19) -> final_score 5/10. The Nov 28 run folder is preserved as muse-spark-1.3-run-2026-11-28 in the scenario dir; the new report is generated by build_res4_rerun.py from official-run-research4-2026-11-29/.
