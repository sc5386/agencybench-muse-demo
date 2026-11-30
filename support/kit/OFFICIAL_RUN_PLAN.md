# Official AgencyBench run — prepared plan (NOT applied, awaiting user approval)

Prepared 2026-11-26 evening from the authors' own code: the fresh clone at
`C:\Users\csccs\AgencyBench-official` (desktop), the scenario `.env` template,
`eval_task.py` fragments, and the full source of `sii-agent-sdk==0.1.5`
(downloaded from PyPI and read line by line).

## The SII-username question — settled as far as the SDK source allows

The SDK (`sii_agent_sdk/query.py`, `validate_auth_config`) has three auth modes:

- `USE_SII` (the default): needs `SII_USERNAME` + `SII_PASSWORD`, talks to
  `https://www.opensii.ai/backend` — a real opensii.ai platform account.
- `USE_OPENAI`: needs ONLY `SII_OPENAI_BASE_URL` + `SII_OPENAI_API_KEY`
  (or `OPENAI_API_KEY`). **No SII account at all.** The SDK README stresses
  these two are what the Bridge uses to reach the model.
- `USE_OPENAI_WITH_SII_TOOLS`: OpenAI endpoint + SII credentials (only for
  SII-hosted tools).

So the `SII_USERNAME` line in the scenario `.env` is not by itself a wall:
the authors' own stack ships a key-only mode that fits OpenRouter exactly.

## Still to verify on the desktop (one short read, needs normal egress)

`eval_task.py` lines ~400–540 (Game/scenario1), specifically:

1. How it builds `SiiAgentOptions` — does it set `auth_type` (and to what),
   and does it map its `.env` vars (`SII_AGENT_API_BASE_URL`, …) onto the
   SDK's `SII_OPENAI_*` names? Known already: line 416
   `sii_username=require("SII_USERNAME")`; lines 460/531 pass it into the
   SDK env dict. If it hardcodes `USE_SII`, the fallback is selecting
   `USE_OPENAI` in the run config (a config value in their pipeline, not a
   code rewrite) — or, worst case, an opensii.ai signup by the user.
2. The vision-evaluator code path for `EVAL_VISION_PROVIDER=qwen`: is that
   client generic OpenAI-compatible? If yes, it can be pointed at OpenRouter
   with `google/gemini-2.5-pro`. If no, the official path is
   `EVAL_VISION_PROVIDER=google` + a Google AI Studio key (user's to create).

## Extra setup fact the README's first steps didn't show

The SDK drives a Node.js bridge: **`@gair/sii-cli`**, installed with
`npm install -g @gair/sii-cli`, Node.js >= 20 required. The Python wheel does
not bundle it (`bridge.py` looks for `sii-bridge` on PATH / `SII_BRIDGE_PATH`).
Check Node on the desktop; install if missing.

## Proposed configuration — Game/scenario1 `.env` (apply only after his OK)

- `SANDBOX_BASE_URL=http://localhost:8080` (already the template value)
- `MAX_SUBTASK_ATTEMPTS=2` (already set; the paper's K)
- Contestant: `SII_AGENT_API_BASE_URL=https://openrouter.ai/api/v1`,
  `SII_TARGET_MODEL=meta/muse-spark-1.3`, `SII_AGENT_API_KEY=` <his OpenRouter
  key — never written by Muse; he sets it on the box>
- SDK key-only mode: `SII_OPENAI_BASE_URL=https://openrouter.ai/api/v1`,
  `SII_OPENAI_API_KEY=` <same key>, `auth_type=USE_OPENAI` if the options
  block exposes it
- Text evaluator (paper: Claude-4-Sonnet; delisted on OpenRouter, nearest is
  4.5): `EVAL_TEXT_API_BASE_URL=https://openrouter.ai/api/v1`,
  `EVAL_TEXT_MODEL=anthropic/claude-sonnet-4.5`, `EVAL_TEXT_API_KEY=` <same key>
- Vision evaluator (paper-exact model): `google/gemini-2.5-pro`, via the
  qwen-slot/OpenRouter if check 2 passes, else Google AI Studio key
- Judges are pricier per token than Spark (Sonnet 4.5 $3/$15, Gemini 2.5 Pro
  $1.25/$10) but judge calls are few and short — a small slice of run cost.

## Run checklist (after his reboot decision)

1. Desktop reboot → HypervisorPresent=True (Docker's blocker; his call, an
   options card is already in front of him in the side chat).
2. Start Docker Desktop; run the sandbox:
   `docker run --security-opt seccomp=unconfined -p 8080:8080 ghcr.io/agent-infra/sandbox:latest`
   (the finisher script from November is also on the box).
3. Python env: venv/conda + `pip install -r requirements.txt` in the clone.
4. Node >= 20 check; `npm install -g @gair/sii-cli`.
5. Verify checks 1–2 above in `eval_task.py`; write the `.env` per the
   proposed configuration (user approves the exact config first; he sets the
   key value himself).
6. `cd AgencyBench-v2\Game\scenario1`, load `.env`, `python eval_task.py`.
   Output: their model-named run folder + `meta_eval.json`, comparable in
   form to the shipped `claude/meta_eval.json` reference.

## Post-engine-start sequence (added 2026-11-26 21:06, while awaiting his GUI report)

State at 21:06: reboot DONE (he did it himself). pip requirements installed
(sii_agent_sdk present), Node 20.19 portable in place, @gair/sii-cli bridge
installed (sii-bridge.cmd verified, foreground npm worked after every
detached Start-Process attempt silently failed). Scenario .env written with
the approved config (Spark via OpenRouter, Sonnet 4.5 text judge, Gemini 2.5
Pro vision judge via the qwen slot, attempts=2). ONLY blocker: Docker
Desktop app runs but the Linux engine never started — the
dockerDesktopLinuxEngine pipe does not exist, so every docker call fails or
hangs, and the sandbox image pull has NOT actually happened yet (earlier
"pull launched" reports went into the broken redirection and the engine was
down anyway).

The main chat has asked him to look at the Docker Desktop window. Branches:

1. Window shows the first-run service-agreement / sign-in screen (most
   likely — the engine never once started in November, so first-run never
   completed): he clicks Accept, skips sign-in, engine starts on its own.
2. Window shows "WSL 2 installation is incomplete" or a WSL error: run
   wsl --update from an admin prompt (his click), then restart Docker
   Desktop. Fallback checks: wsl --status, wsl -l -v (docker-desktop distro
   should exist and reach Running once the engine is up).
3. Window shows the engine running / whale icon steady: the pipe should
   exist; verify with a short docker version call before anything else.

The moment the engine answers, in order (no further decisions needed):

a. Relaunch the image pull DETACHED with a log file (Start-Process pattern
   that worked for pip; foreground SSH dies at ~31s of silence and the pull
   is 12 GB): docker pull ghcr.io/agent-infra/sandbox:latest. Poll with
   short docker images calls until the image is listed.
b. Start the sandbox: docker run -d --name agencybench-sandbox
   --security-opt seccomp=unconfined -p 8080:8080
   ghcr.io/agent-infra/sandbox:latest ; verify http://localhost:8080
   returns 200.
c. Launch the official run detached with its log: from
   AgencyBench-v2\Game\scenario1, the clone venv python on eval_task.py,
   with the Node 20 dir on PATH (the SDK bridge needs it). Poll the
   model-named run folder for meta_eval.json.
d. Deliver the run folder + meta_eval.json to him in chat, with the final
   OpenRouter spend for the run stated plainly.
