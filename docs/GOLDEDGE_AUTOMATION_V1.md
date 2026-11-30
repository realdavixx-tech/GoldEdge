# GoldEdge automation qualification and controller design

## Operator qualification · 30 November 2026

The operator used bundled Codex CLI from normal Windows PowerShell. The previously documented nested desktop call failed before inference due to local CLI state permissions. Direct execution succeeded in the operator’s shell. These results are operator reported.

| Run | Requested configuration | Observed evidence |
| --- | --- | --- |
| Direct smoke | `gpt-6-luna`, low, read-only | CLI header showed the requested model and effort. Final response `GOLDEDGE_OK`. |
| JSONL smoke | `gpt-5.6-luna`, medium | Completed with `GOLDEDGE_ROUTING_OK`. Usage was 16,653 input, 11,776 cached input, 11 output and 0 reasoning output tokens. |

The JSONL stream did not independently expose actual model metadata. The human CLI header confirms the first run’s selected configuration as displayed by the CLI. Neither observation establishes backend routing beyond the available evidence. See the [phase 1 record](https://github.com/realdavixx-tech/GoldEdge/blob/7f10adca3b92f0942f249e7ec4280895e8ac3119/docs/research/CODEX_AUTOMATION_QUALIFICATION_2026_11_30.md).

## V1 design and evidence

[Controller runbook](../automation/README.md). The controller selects from six configured routes, executes deterministic functions locally and opts into AI only with an explicit launch flag. It reserves an attempt in durable per-user state, then invokes a tool-free Codex turn from an isolated temporary directory under a read-only policy. Results record requested routing and leave the observed model and effort unknown when JSONL does not attest to them. Session budget, STOP, output contract and atomic checkpoints constrain continuation. Explicitly configured escalation is limited to a valid turn that misses its output contract. Quota integration and write-enabled Codex remain disabled.

Implementation verification uses mocked Codex streams and synthetic subprocesses with no account usage. The operator’s successful direct CLI tests qualify the preceding CLI smoke cases. The V1 end-to-end live launch still needs the separate operator smoke with the checked-in launcher. These are engineering observations with no bearing on market research, strategy acceptance or deployment.

The Windows deterministic PowerShell launcher passed with disposable state. On Windows with Python 3.13 and Polars 2.2.0, the 16 focused controller tests and the full 254-test regression suite passed. The timeout and STOP tests used a synthetic child process.
