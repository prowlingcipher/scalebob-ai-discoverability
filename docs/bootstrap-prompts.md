# Bootstrap prompts

Replace bracketed values with your actual private paths or scope. Do not paste credentials, invent approval or reuse another participant's billing details. These prompts authorize no paid calls or schedules by default. Keep company outputs outside the toolkit and Git.

## Ordinary ChatGPT or Claude

Upload the appropriate bundle from [chat/](../chat/README.md) and the needed private files. For Company Context:

```text
Use the attached Company Discoverability Context instructions in research mode.
Company website: [URL]. Objective: [commercial objective, or unknown].
First state your actual file, command and permitted web capabilities. Read any
supplied context before starting. Gather accessible public evidence and clearly
separate facts, company claims, founder strategy and inference. Preserve unknowns,
contradictions and source restrictions. Do not spend money or invent evidence.
Return complete company-profile.md, sources.csv and review-questions.md under
schema 0.1, a concise founder summary, coverage/limitations and validation status.
Do not mark the draft founder-approved or begin answer collection. If commands
or hashing are unavailable, say VALIDATION NOT RUN and return complete named
files or separate code blocks for private saving. Stop for context review.
```

For a saved context and Workflow 1:

```text
Follow the attached Buyer Discovery Intelligence bundle in workshop mode.
Use the supplied company context and retain its actual approval state. Research
and qualify commercially relevant buyer questions from permitted evidence before
freezing the library: three unbranded and one branded question. Distinguish observed
buyer questions, search-derived signals and inferred scenarios. Use [language and
geography, or ask if missing]; do not invent demand. Prepare the exact questions
and collection plan for review. No paid calls are authorized yet. If complete
saved answers are supplied, import them with their actual provenance; otherwise
stop at the collection gate and explain the manual fallback. Return the full
private evidence package and concise brief; label unrun validation explicitly.
```

For Workflow 2:

```text
Follow the attached Discovery Execution bundle in workshop mode. Read the entire
supplied validated Workflow 1 package. Reuse context and saved evidence; do not
repeat research or collect answers. Prepare up to three commercially useful
actions and one or two substantive assets, with evidence, conditional claims,
precise verification tasks and acceptance checks. Keep actual founder decisions
empty until given. No paid calls, company website edits, publication or outreach.
Return complete files, a concise execution brief and actual validation status.
Stop for review of exact asset versions.
```

For Workflow 3 in an ordinary chat, use the Grok Bot cycle prompt below with the attached automation bundle and your real capabilities. A chat session without persistent files cannot be described as a deployed recurring agent. Save the complete workspace between sessions; an operator must bind and seal unsealed files before automated consumption.

## File-capable coding agent

Open the extracted toolkit folder; a fork or Git checkout is optional.

```text
Read AGENTS.md and START-HERE.md in this toolkit. Work only on my private company
files at [ABSOLUTE PRIVATE COMPANY ROOT]; keep the toolkit unchanged. Inventory
existing company context and complete saved Workflow 1/2 packages. If context is
missing, execute the Company Context skill in research mode using [WEBSITE], then
stop for its real review gate. If validated upstream packages exist, use the
Discovery Automation skill to coordinate one zero-spend historical replay in
[NEW OR EXISTING PRIVATE WORKSPACE]. Read existing policy/history before creating
anything. Reuse evidence; do not repeat research or collect new AI answers.
Perform permitted local steps yourself, validate each handoff and present the
recurring brief and exact pending action revisions. Preserve original evidence,
draft status, decisions, implementation and verification as distinct records.
No paid calls, external changes, outreach, schedule activation or publication.
Do not invent approval, hashes or test results. Stop only at a real missing-input,
authorization, integrity or founder-decision gate, and explain what is needed.
```

To begin a new real Workflow 1 run instead of replay, use the Workflow 1 prompt above with `skills/buyer-discovery-intelligence/SKILL.md`. Review the concrete research/answer plan and your Treg billing team before separately granting a ceiling. A historical replay must not silently become live collection.

## Grok Bot desktop

First complete [native Treg setup](treg-setup.md) and [persistent workspace setup](grok-bot-deployment.md). Give Grok Bot this prompt:

```text
Use the ScaleBob toolkit at [ABSOLUTE TOOLKIT PATH]. Read AGENTS.md and
skills/discovery-automation/SKILL.md, including its agent-entry and contracts.
Use only my persistent private company directory [ABSOLUTE COMPANY ROOT] and
workspace [ABSOLUTE WORKSPACE PATH]. Confirm these files remain readable and
writable across sessions. Use my native Treg connection only for free metadata
checks: verify authenticated billing team, available balance and current endpoint
pricing. Show the identity privately; stop if it differs from my intended team
[TEAM NAME TO VERIFY]. Do not make a paid endpoint call.

Start or resume one founder-supervised historical replay from my existing complete
context and Workflow 1/2 packages. No new research or AI answers. Keep provider
budget zero, cadence disabled and external execution disabled. Read existing
policy, current cycle, action ledger and decisions first. Coordinate permitted
steps yourself through the private recurring briefing. Preserve exact versions,
source dates and unresolved claims. Return validation results and real pending
choices. Do not implement assets, publish, contact others or enable a routine.
```

When giving a decision, use this separate prompt with exact current values:

```text
Inspect the current workspace/cycle and current action binding first.
My decision for [ACTION KEY], revision [N], fingerprint [EXACT VALUE] is
[approve/revise/defer/reject], with notes [ACTUAL NOTES]. Record my actual identity,
authority and timestamp through the supported instruction format. Approval is
review of this asset version, not permission to publish or a verified outcome.
If this refers to a superseded cycle or changed asset, explain the mismatch and
ask for the applicable current decision; never transfer approval automatically.
Resume only the current applicable cycle, validate and return the updated brief.
```

A repeat of the same completed invocation should return cached results without replacing a later briefing. A new asset revision requires a new trigger after completion; use `--resume` only for applicable pending work or new current-cycle instructions. The routine proposal in the deployment guide is a future setup plan, not an activation command. One owner-confirmed scheduled live test is documented separately; it does not validate this participant's deployment or long-term weekly reliability.
