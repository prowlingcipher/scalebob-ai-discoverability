# Workflow 3 — participant quick-start

This connects the existing company context, discovery observations and prepared assets. Use a private folder outside the toolkit checkout. Nothing here installs an always-on agent or grants spending, publication, outreach or website-edit authority. Workshop and comprehensive reuse the same workflows and output formats. Workshop discovery reports are prepared in advance; live initiation does not promise a report in 5–8 minutes.

## First safe offline example

Python 3.10+ and timezone data are sufficient; no package install, API key, model call or credit is needed. From your authorized toolkit checkout:

```bash
python3 scripts/build_automation_example.py --output /tmp/my-synthetic-automation
python3 scripts/discovery_automation.py validate --workspace /tmp/my-synthetic-automation/workspace
```

Choose a new output path each time. Open `example-results.json`, `workspace/recurring-brief.md`, `cycles/`, `action-ledger.jsonl`, `decisions/` and `execution-receipts.jsonl`. The fictional example prepares two distinct cycles, blocks a zero-budget request and produces a quiet final cycle, records synthetic approve/defer/reject, copies and verifies exact approved bytes in a sandbox, suppresses rejected candidates, resets changed versions and resumes an interrupted stage. No actual company approval or product test is implied. Its complete acceptance suite also exercises budget exhaustion and source/receipt failures.

To test one delayed offline trigger (still not a model or deployed schedule), have the agent save a private adapter config using your example workspace, `synthetic: true`, actual synthetic-test authorization and `runner: {"kind":"offline-test","timeout_seconds":30}`. Save a new job with `trigger_type: timer-smoke`, `data_mode: synthetic`, stable new ID. Run:

```bash
python3 scripts/discovery_trigger.py --config /tmp/my-synthetic-adapter.json --job /tmp/my-synthetic-timer-job.json --delay-seconds 2 --execute
```

Inspect the actual receipt in `workspace/trigger-receipts/`. Repeating the same trigger returns cached and does not invoke the runner again.

## One instruction for your company

Give your file-capable agent the existing complete Module 00/W1/W2 private packs and this instruction:

> Use skills/discovery-automation/SKILL.md. Set up or resume one founder-supervised cycle for the supplied private company workspace. Read the accepted policy, existing context, discovery evidence and prepared assets. Execute permitted steps yourself and continue through the private decision briefing; do not ask me to launch each workflow separately. Start with historical replay, zero new provider spend, schedule disabled and external execution disabled. Preserve unresolved claims and actual decisions. Stop only for real missing input, authorization, access or review gates. Do not invent approvals, new observations or verified outcomes.

The agent prepares the policy from actual source hashes/settings and your scoped instruction. Ask only for truly missing decisions; a future cadence can stay disabled while an authorized replay completes. Never accept the sample placeholder policy as an actual company authorization. Material new company truth or prompt changes need a reviewed new baseline, not an incompatible trend.

Exact local commands, replacing paths with your private inputs:

```bash
python3 scripts/discovery_automation.py init --workspace /private/new-workspace --policy /private/accepted-policy.json --w1 /private/current-w1 --w2 /private/current-w2 --prior-w1 /private/prior-w1
python3 scripts/discovery_automation.py run --workspace /private/new-workspace --job /private/job.json
python3 scripts/discovery_automation.py validate --workspace /private/new-workspace
```

Omit `--prior-w1` when no prior exists. `job.json` starts from the supplied template; a repeated ID must preserve its content. Historical replay carries actual old capture dates and no new spending. Read the brief and comparison coverage before interpreting a change. Missing/failed/partial/changed prompts do not become target absence. Single draws do not establish a trend.

An agent with applicable future live authority reads any awaiting-agent job, checks prices/balance, submits a `collection` plan via `--completion`, collects and analyzes through W1, supplies its actual W1 and cost, then authors only useful new W2 work and supplies that package. Same command/trigger, no founder initiation between these stages:

```bash
python3 scripts/discovery_automation.py run --workspace /private/company --job /private/cycle.json --completion /private/stage-completion.json --resume
```

No live collection or separate model spending is authorized by this quick-start. See the workflow/contract references for exact plan fields. `awaiting-agent` is a pending agent stage; `complete` is a prepared review checkpoint, not all actions completed.

## Review, resume and retain history

The brief lists up to three decisions with exact assets/revisions. Say approve/revise/defer/reject for the actual reviewed version. The agent writes your attributed packet using `assets/control-instructions.json`, copied exact binding and real time, then:

```bash
python3 scripts/discovery_automation.py run --workspace /private/company --job /private/cycle.json --instructions /private/actual-decisions.json --resume
python3 scripts/discovery_automation.py validate --workspace /private/company
```

Repeating a completed cycle with the same recorded instructions returns cached results, with or without `--resume`; it does not replace the current brief or comparison baseline. New instructions must use the current cycle's job and the applicable current action binding. An older cycle rejects new instructions rather than taking over current state. Inspect the current ledger before resubmitting a late decision; never transfer approval to a changed asset automatically. Changed instruction contents require a new instruction ID.

`--completion` supplies unfinished stages, not replacements for completed work. Completed cycles with no new instructions return cached even if a completion packet is repeated. To ingest revised assets after completion, prepare the separate W2 package and use a new trigger with current source refs. `--resume` recovers the current interrupted cycle; superseded interrupted work requires operator review rather than replay over a newer cycle.

An approval only approves prepared work. Real publication/execution is unsupported and stays blocked here. Changed asset/evidence/dependencies require renewed review. Deferred/rejected work is not silently reproposed. Later founder-reported implementation and operator verification remain distinct actual evidence records; preserve original source W2 status. A precise handoff should identify the target, reviewed payload, outstanding prerequisites, execution permission and acceptance checks.

Keep the whole workspace and checksum inventory, not just the brief. All canonical source/working/cycle references are relative and portable. Periodic protected backups are needed; hashes detect divergence but do not provide fully transactional crash recovery. Inspect locks/partial operations with an operator; never blindly delete state to retry.

## Ordinary chat and recurring operation

With no local files/commands, upload the complete private packages plus `chat/discovery-automation.txt` to a service you are authorized to use. Ask for the same cycle and named files. State which attachments were actually read. The bundle contains all three skills/contracts and W3 instructions, but attachment/context limits vary; if the assistant cannot read every required file, stop for staged file access. Without command/hash tools, keep outputs **UNSEALED / VALIDATION NOT RUN** and save exact founder statements for a local operator to bind/seal. Do not claim automated deployment or a tested chat runtime.

For later recurrence use [the neutral adapter and Linux scheduling recipe](../skills/discovery-automation/references/scheduling.md). Owner-selected cadence/validity, permitted providers/settings, per-cycle/period ceilings, separate model costs, actual account access, delivery and pause/revoke are setup decisions. Scheduled collection may proceed within that accepted standing authority; it must stop at its bounds. Default delivery only saves the private brief. Systemd/headless-agent deployment, conventional chat and external orchestration products need their own actual trials. No schedule is enabled by these instructions. See [Grok Bot deployment](grok-bot-deployment.md) for the native connector and the bounded results of one successful scheduled live test; long-term weekly reliability remains unverified.

## Optional branded review copy

Export the validated saved pack using [the report design system](report-design-system.md). HTML works offline with embedded licensed assets; PDF printing is optional. Use a new private export directory and retain its receipt/notices. This does not rerun research, authorize actions or replace the complete evidence package.
