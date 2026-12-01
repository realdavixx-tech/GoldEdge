# Controller V2.1 controlled engineering qualification

V2.1 adds an offline qualification path beside V1. Only disposable synthetic fixtures can be materialized through it. There is no worker launcher and no Git or GitHub mutation in the qualification module. The V1 controller, queue, runner, checkpoint and runtime behavior are unchanged.

## Try the dry run

From the checkout, in Windows PowerShell:

```powershell
Get-Content -Raw automation/engineering_manifest.example.json |
    python -B -m automation.engineering_qualification preview
```

The example is ASCII. Other manifests supplied to the CLI must be UTF-8. Output includes the validated plan and its fingerprint, the logical writable root, disabled worker execution and the four approval boundaries. The CLI denies unresolved dependencies. An embedding trusted host can supply known completed assignment IDs.

The schema is version 1. Use a fresh canonical UUIDv4 per assignment. Keep a single ID and manifest hash paired in operator records and use a new ID when changing the plan. There is no durable V2.1 assignment ledger or cross-process ID registry. The manifest includes objective, exact permitted files, prohibited path prefixes, dependency IDs, acceptance criteria, test argv, a V1 model category and bounded limits. Model, timeout, attempt and invocation fields describe a plan. The fixed test argv is advisory metadata. No manifest field can launch a process in V2.1.

To exercise the full fixture flow, use `fixture_workspace` with a parsed manifest and explicit synthetic bytes. The context manager makes a disposable local directory outside Git and accepts only exact permitted files under `fixture/`. A trusted test can edit the fixture, then call `review()` to compare file hashes, lengths and modes to the baseline. The diff bounds additions, deletions and edits. It rejects unexpected paths and file types. Authorization uses a separate operator confirmation for each action in order: stage, commit, push, create PR. Each simulated receipt binds the action to the reviewed manifest and diff, and changes invalidate the chain. There is no persistence, signing, subprocess execution or publishing behind a receipt.

## Threat model and enforcement

Treat manifests and proposed files as untrusted. Trust the local caller, the operating system and a quiescent review directory. Use fabricated fixture content only. Names and suffixes place no guarantee on what file contents contain.

| Threat | V2.1 application control | Enforcement limit |
| --- | --- | --- |
| Traversal, rooted and drive paths, UNC, ADS, devices, case aliases | Lowercase portable components, literal file allowlist, deny prefixes, no arbitrary source paths | Applies to this module’s validation and review only |
| Symlinks, junctions, reparse points, hardlinks and Git metadata | Inspect filesystem types and attributes before reading, reject linked ancestors and entries, accept regular single-link files | Path checks are not race-proof against a concurrent writer. No worker may run during review |
| Protected files, private archives and credentials | No checkout, environment export, credentials, or protected files are staged into the fixture. Exact paths, denylist and bounded file type/size policy | Does not confine what another process or the current host identity can read or write |
| Arbitrary commands and Git side effects | Test argv must match a fixed allowlist. No entry point launches a worker, runs listed tests, or executes Git or GitHub actions | Does not qualify future subprocess containment or Git credential segregation |
| Stale or unattended publication | Re-scan before and after the explicit operator callback; receipts bind to reviewed changes and expire on a changed diff | Trusted in-process callback only. A receipt is not a credential or permission to publish |

The installed Windows CLI `0.171.0-alpha.13.2` advertises `codex exec --sandbox workspace-write` and a restricted-token command wrapper under `codex sandbox`, including named permission profiles, explicit readable roots for supplied sandbox state and a network-disable option. The installed help describes interfaces. A nested Windows sandbox invocation returned access denied in the desktop environment. V2.1 ran no live write-enabled turn and has no independent observation of enforced filesystem, process or network restrictions. A worktree, temporary directory, path validation and instructions do not create an OS security boundary.

V1 still uses its existing per-user lock, STOP, checkpoint and resume behavior, ChatGPT-only authentication, read-only AI mode and invocation caps. V2.1 does not consume V1's budgets or modify its state.

## Local verification

On Windows with Python 3.13, the PowerShell preview returned the fixture manifest and reported execution disabled. The focused run used `python -B -m unittest discover -s tests -p test_engineering_qualification.py -q`. It ran 18 tests with one skip. The full run used `python -B -m unittest discover -s tests -q`. It ran 284 tests with one skip and no failures. The hardlink and Windows junction tests passed. Windows denied creation of the file symlink fixture (error 1314), so that probe was skipped locally. These results exercise the application review logic with disposable fixtures. They do not measure sandbox containment.

## Recommended V2.2 qualification

1. Obtain separate authorization. In a disposable Windows VM or equivalent independently isolated host, use a dedicated low-privilege worker identity without access to the primary checkout, market storage, registries, credentials or private artifacts. Review the installed CLI's profile and effective identity. Deny network and process capabilities for the initial deterministic probes. Pin and record the CLI version, effective policy and fixture hashes.
2. Run deterministic synthetic probes under the candidate OS sandbox before allowing a model. Verify permitted edits work and outside sentinel writes and reads fail. Include direct paths, aliases, parent replacement and concurrent link swaps, junctions, hardlinks, process spawning, inherited handles, network attempts, timeout and STOP with descendant cleanup. Verify from the trusted host and record results. Any missing or failed control keeps live write execution disabled.
3. Prove trusted review uses a quiescent or independently captured immutable snapshot and cannot stage a changed artifact after confirmation. Exercise approval expiry, replay and restart, task identity and dependency binding, crash recovery, bounded output and an independent reviewer. Keep repository credentials and publication in the trusted host; qualify staging, committing, pushing and PR creation separately.
4. Only after independent sign-off and explicit authorization, consider a single attended model test on synthetic files. Confirm requested and observed routing separately, reuse V1 limits and STOP semantics, and keep historical data, reserved periods, experiments, trading, remote management and unattended writes outside this qualification.
