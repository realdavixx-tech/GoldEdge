# GoldEdge Autonomous Controller V1

V1 runs a serial queue of deterministic Python operations and optional read-only Codex turns. The included demo hashes a synthetic string and, when enabled, asks Codex for one fixed token. See the [qualification and design record](../docs/GOLDEDGE_AUTOMATION_V1.md).

## Run from normal Windows PowerShell

Run this from a directory where the clone target does not exist. Python 3.10 or newer must be on PATH. The controller uses the standard library. AI mode requires an installed Codex CLI with an existing ChatGPT sign-in.

```powershell
git clone --single-branch --branch codex/goldedge-autonomous-controller-v1 https://github.com/realdavixx-tech/GoldEdge.git C:\GoldEdge-controller-review
Set-Location C:\GoldEdge-controller-review
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\automation\run.ps1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\automation\run.ps1 -EnableAI
```

RemoteSigned applies only to the launched Windows PowerShell process. If managed policy blocks the script, use `python -B -m automation.controller` for the deterministic run and `python -B -m automation.controller --enable-ai --codex-path 'C:\Path\To\codex.exe'` for AI.

The first run executes only deterministic tasks. The second resumes and attempts the AI demo. Expect a completion record for `demo-ai-v1` with `exit_code: 0`, token usage, and a final message hash. The completion contract is `GOLDEDGE_CONTROLLER_OK`. JSONL does not independently confirm the actual model or effort, so both observed fields remain null.

Discovery order is explicit `-CodexPath`, `config.json` override, `codex.exe` on PATH, then the current registered OpenAI.Codex package. The path override must be absolute and trusted.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\automation\run.ps1 -EnableAI -CodexPath 'C:\Path\To\codex.exe'
```

## Queue and routing

Configuration sets a 90 second CLI deadline, up to two attempts per task and five AI attempts per session by default. `queue.json` is an ordered array of unique task IDs. Append new reviewed tasks or assign a new ID when changing an attempted task. The deterministic operation `sha256_text` accepts inline text and has no filesystem input or shell execution.

AI entries specify `id`, `kind: ai`, `category`, `input_class: public` or `synthetic`, and an inline `prompt`. Audit the actual prompt before enabling AI. The label is an operator declaration. The controller cannot recognize confidential text from a label. An optional `expected` string is compared to the trimmed final reply. Optional `escalate_to` requires that output contract and a higher configured category. Only a completed turn that misses the contract can trigger this escalation. Timeout, CLI failure, authentication rejection and malformed output halt the session without fallback.

| Category | Model | Reasoning |
| --- | --- | --- |
| `routine` | `gpt-6-luna` | low |
| `documentation` | `gpt-6-luna` | medium |
| `routine_coding` | `gpt-6-luna` | high |
| `complex_engineering` | `gpt-6.2-sol` | medium |
| `architecture_validation` | `gpt-6.2-sol` | high |
| `advanced_research` | `gpt-6.2-astra` | high |

## State, STOP and recovery

Runtime files live under `$env:LOCALAPPDATA\GoldEdge\controller-v1`. Keep this directory private and outside Git. A per-user OS lock serializes queues across checkouts. State is committed atomically before each AI attempt and after its outcome. Completed tasks are skipped on restart. A pending task can resume in the next controller session after its session cap is reached. Counted attempts stay counted.

```powershell
$runtime = Join-Path $env:LOCALAPPDATA 'GoldEdge\controller-v1'
New-Item -ItemType Directory -Force -Path $runtime | Out-Null
$stopFile = Join-Path $runtime 'STOP'
New-Item -ItemType File -Path $stopFile -Force | Out-Null
```

STOP persists and interrupts an active controller child on the next poll. If the process tree cannot be confirmed stopped or the controller crashes after checkpointing, a `running` record blocks execution. Inspect `state.json` and confirm the older CLI process and its children have exited before acknowledging recovery. Leave STOP in place during recovery:

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\automation\run.ps1 -Recover demo-ai-v1
```

Use the actual task ID for recovery. When ready, remove the STOP marker with `Remove-Item -LiteralPath $stopFile` and relaunch. A clean STOP keeps an interrupted attempt eligible to resume within its remaining budget. A terminal failure remains in state. Review its cause before queuing a replacement with a distinct ID.

Exit codes are 0 for completed enabled work, 1 for task failure, 2 for blocked configuration, state, lock or cleanup, 3 for STOP or interruption, and 4 when AI work remains after the session cap.

## Data and execution limits

The controller uses ChatGPT status checks and an enforced ChatGPT login configuration, a screened subprocess environment, an empty temporary working directory, read-only sandbox and no approval requests. It ignores user configuration for execution and disables shell, hooks, plugins, delegation and web search. V1 accepts inline public or synthetic inputs only. Read-only mode alone provides no guarantee of host read isolation. Do not point this controller at protected datasets, repositories with sensitive work, registries or frozen experiment artifacts. An unexpected item in the JSONL stream invalidates the result.

State and console output retain only task IDs, routing, classified outcomes, durations, exit codes, measured usage and hashes. They omit raw prompts, CLI stdout/stderr, thread IDs and replies. A successful freeform task (no `expected`) writes a separate local `<task-id>.result.json` containing the raw final answer. Treat this as untrusted content and keep it out of Git. V1 does not implement a live quota reader, automatic fallback, purchases or write-enabled Codex.

## Synthetic tests

```powershell
python -B -m unittest discover -s tests -p test_automation_controller.py -v
```

These tests mock CLI I/O and use disposable state. The Windows timeout and STOP test uses a sleeping Python child and the system process-tree termination command. Run outside the desktop sandbox if process inspection is restricted. The full repository suite also requires Polars 2.2.0.
