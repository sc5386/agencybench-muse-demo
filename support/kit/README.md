# AgencyBench × Muse Wonder — Live Demo (prototype)

A mini-app that runs an **AgencyBench-style harness** — isolated workspace,
tool calls (write/read/list/shell), rubric evaluation — against
**Muse Wonder** via the **Meta Model API**, so you can demo live what the
AgencyBench paper (arXiv:2601.11044) measures: the same model behaves
differently in a different scaffold.

## Run it (Windows desktop)

```bat
start.bat
```
or `python app.py`, then open <http://localhost:8770>.

- Paste your **Meta Model API key** (from dev.meta.ai) into the key field.
  It is held in the app's memory for that run only — never written to disk,
  never logged. Do not paste it into chat.
- Defaults: base URL `https://api.meta.ai/v1`, model `muse-wonder-1.0`
  ($4 / $20 per million input/output tokens).
- **Mock mode** rehearses the entire loop offline with a stand-in model —
  $0 spend, ideal as a demo-day backup if the venue network misbehaves.
- Scenarios are **Task 1 only** (Tic-Tac-Toe / Gomoku, adapted from
  AgencyBench-v2 Game scenario4 / scenario1). A full AgencyBench scenario
  averages ~1M tokens, ~90 tool calls and hours — not live-demo material.
  This cut runs in minutes; watch tool calls stream, the deliverable render,
  and the rubric score land (also saved as `runs/<run-id>/meta_eval.json`,
  mirroring the benchmark's output format).

## Going further: the real benchmark harness

`make_agencybench_env.py` writes a `.env.demo-muse` for a genuine
AgencyBench-v2 scenario folder, pointing the benchmark's own SII Agent SDK
at `muse-wonder-1.0`:

```bat
git clone https://github.com/GAIR-NLP/AgencyBench
python make_agencybench_env.py AgencyBench\AgencyBench-v2\Game\scenario4
```

Game/Frontend scenarios also need their Docker sandbox
(`docker run --security-opt seccomp=unconfined --rm -it -p 8080:8080 ghcr.io/agent-infra/sandbox:latest`)
and a vision-evaluator key, per the repo README.

## What this is / isn't

This harnesses Muse Wonder **the model**. It is not the personal Muse
agent from the Muse app — no memory of you, no connectors, no approvals
layer. That separation is the demo's point: model × scaffold.

## Test

```bat
python test_mock_run.py
```
Starts the app, runs a mock run end-to-end, asserts score ≥ 8/10 and that
the preview serves. No key, no spend.
