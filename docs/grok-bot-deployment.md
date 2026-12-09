# Grok Bot desktop deployment guide

Target: the current Grok Bot desktop application as of **10 December 2026**; a specific version was not recorded. Interface labels and scheduling features may change. This guide is adaptable setup guidance, not a platform-specific core dependency.

Official references: [download](https://grok.com/bot/download), [getting started](https://docs.grok.com/grok-bot/get-started), [computer and apps](https://docs.grok.com/grok-bot/computer-and-apps), [skills/routines/automations](https://docs.grok.com/grok-bot/skills-routines-and-automations), [routine triggers](https://docs.grok.com/grok-bot/routine-triggers). The owner supplied these links and the native Treg procedure; their pages were inaccessible in the packaging environment. Use the current product interface and official instructions where they differ from labels below.

## What is established

| Capability | Evidence boundary |
| --- | --- |
| GitHub access, persistent files and Python execution | Owner-reported successful interactive desktop deployment checks; GitHub is optional for ZIP users |
| Historical replay, founder decisions, revised assets and resume idempotency | Owner-reported successful desktop checks; local regression coverage also exercises these contracts |
| Native Treg plugin and metadata connectivity | Owner-tested through Connect apps; participants must verify their own billing identity |
| Actual scheduled live collection | **One successful automatic scheduled test on 10 December 2026**, owner-confirmed; bounded results below |
| External website execution, publication, outreach | No integrated real external executor; not authorized by setup or asset approval |

## Completed scheduled live test

The owner confirmed one successful Grok Bot scheduled live orchestration test on **10 December 2026**. It used an actual automatic scheduled invocation and obtained **eight successful fresh ChatGPT/Gemini captures**. Treg expenditure was **$0.0208 within the $0.025 ceiling**, with approximately **14m 52s** execution time. Historical comparison, persistent decisions, duplicate prevention and post-run spending lockdown were verified. No new execution asset was required during this quiet cycle.

This anonymous summary is based on the owner's completed test report; release preparation did not rerun it or collect new answers. Private observations, company identity, account identifiers, call IDs and private paths are excluded. **One successful scheduled test does not establish long-term weekly reliability or unrestricted external execution.** Each participant must still validate their own runtime, permissions, account and spending limits.

Release preparation does not activate a routine, collect new answers or use provider credits. Local synthetic trigger tests remain separate from the owner-confirmed live test.

## Set up files and the native connector

1. Install/open the official desktop application. Extract the universal toolkit ZIP into a stable local folder; do not fork the repository. Grant the Bot access only to the toolkit and your separate private company workspace. Confirm your platform's permission and private-data policies.
2. Use a persistent directory, for example `~/ScaleBob-private/company-a/`, outside Git and the toolkit. Keep context, complete Workflow 1 and 2 runs, automation workspace, inbox and backups there. Use a separate root per company; do not put attendee rosters or other recipients' packs in the Bot's allowed directory.
3. Ask the Bot to read a harmless marker file, save a second marker, close/reopen the session and read it again. Then run `python3 --version` and the synthetic validation commands in START-HERE.md. Record actual version, paths and results privately. Do not assume attachments or temporary chat storage persist across restarts.
4. Open **Connect apps → search Treg → Treg by Superdesign** (one connector and one skill), choose **Connect**, and authenticate with your own Treg account and billing team. The owner-tested native path needed no terminal installation, provider API key or manual MCP configuration.
5. Run only the free identity/balance/catalog checks in [Treg setup](treg-setup.md). If unavailable, use the explicitly labelled OAuth remote MCP fallback there, or manual answer imports. Do not silently substitute providers.
6. Give the Bot the [Grok Bot bootstrap prompt](bootstrap-prompts.md#grok-bot-desktop). Instruct it to read `skills/discovery-automation/SKILL.md` and its entry/reference files. Adding a skill/routine through the current UI should point to those canonical instructions, not a shortened replacement that drops gates.

## First supervised cycle: saved evidence, zero spend

Supply complete existing context/W1/W2 packages. The Bot verifies currentness and prepares a real policy with the correct company/source hashes, scope, mode and actual owner authority. Default to historical-replay, zero provider allowance, `cadence.enabled: false`, `external_execution_enabled: false`, and private-file delivery. Real companies use `synthetic: false`; never use synthetic approvals to unblock their decisions.

The existing entry performs permitted work without asking you to launch each workflow manually. These are the local boundaries, with actual private paths and a new destination:

```bash
python3 scripts/discovery_automation.py init --workspace /private/company/workspace --policy /private/company/accepted-policy.json --w1 /private/company/workflow-1 --w2 /private/company/workflow-2 --prior-w1 /private/company/previous-workflow-1
python3 scripts/discovery_automation.py run --workspace /private/company/workspace --job /private/company/cycle.json
python3 scripts/discovery_automation.py validate --workspace /private/company/workspace
```

Omit `--prior-w1` if no prior exists. The Bot must author actual valid policy/job files from supplied authority and templates; placeholders are not authorization. Replaying saved answers is not new research or a trend. `awaiting-agent` means the Bot has a stage to complete; missing authority, evidence, access or real decisions remain genuine gates. Read the brief, coverage, costs, `automation-state.json`, current cycle, `action-ledger.jsonl`, `decisions/` and receipts. Keep complete packages and backups.

## Founder decisions and controlled resumption

Review each named action and the exact artifact revision/fingerprint. Give an actual approve/revise/defer/reject statement. The Bot records it with your attribution and the current binding, then resumes the current applicable cycle:

```bash
python3 scripts/discovery_automation.py run --workspace /private/company/workspace --job /private/company/current-cycle.json --instructions /private/company/actual-decisions.json --resume
python3 scripts/discovery_automation.py validate --workspace /private/company/workspace
```

Repeating identical instructions for a completed cycle returns cached without changing the latest briefing or comparison baseline. New late instructions against a superseded cycle are rejected: inspect current action state and submit only the applicable current binding. Revised completed assets are ingested through a new trigger and renewed review, not by replacing a completed stage with `--completion`. Resume interrupted current work; do not reset state, delete receipts or replay an older cycle over a newer one.

Prepared work, version approval, actual implementation and verified outcomes are separate. An `approve` decision alone does not permit publication. The built-in executor is confined synthetic local copying; genuine external implementation needs a separately authorized operator/integration and attributable receipts. Do not claim it happened because a draft exists.

## Recurring setup proposal — validate your own deployment

Prepare a routine through the current **skills/routines/automations** and **routine triggers** interfaces, following official docs. Do not enable it during setup review. Save a proposal containing:

- Stable toolkit/workspace paths, authenticated agent identity and the same canonical agent entry.
- Chosen weekday/time/timezone, expiry, pause/revoke method and delivery destination.
- Reviewed company scope, exact prompt set and provider settings; verified Treg billing team; current price/balance checks; per-cycle and period ceilings; separate model costs.
- A unique stable scheduled-slot trigger ID, retry/unknown-charge handling and a single writer; duplicate slots must reuse the same fixed job.
- Access after restart, machine/session availability, connector authentication in the actual scheduled runtime, and how the owner receives pending decision requests.

The accepted policy is versioned via existing `set-policy`; a UI schedule is not budget authorization. Keep schedules and external execution disabled until the actual owner authorizes activation. Before a future activation, conduct a separately authorized one-shot run in the exact scheduled runtime. Then observe a real scheduled occurrence, inspect complete captures/charges/state, repeat the same trigger to prove duplicate prevention, test a blocked gate and controlled resume, and demonstrate pause/revoke. For your own deployment, keep validation **PENDING** until its real results are available; the documented owner test does not transfer account access, authority or validation to another runtime. Do not auto-retry uncertain charged requests.

Suggested routine instruction, saved as a proposal only:

```text
Read the ScaleBob automation skill and the accepted policy in [PRIVATE WORKSPACE].
For this authorized scheduled slot [STABLE SLOT ID], use the same agent entry as
interactive operation. Verify persistent files, current cycle/baseline, actual
billing identity, prices and remaining policy budget before any paid stage.
Execute only permitted work and return the private briefing. Stop at real gates.
Preserve exact decisions and implementation/verification distinctions. Do not
buy credits, retry paid calls, substitute providers or perform external changes.
Record actual results and failures; do not infer success from the routine firing.
```

For a platform-independent file/argv adapter and a separately approved Linux scheduling path, see [scheduling reference](../skills/discovery-automation/references/scheduling.md). Do not assume Grok Bot exposes a particular command-line runner or that a plugin authenticated interactively will work unattended. A saved private brief is not an externally delivered notification.
