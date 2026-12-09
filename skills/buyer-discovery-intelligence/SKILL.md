---
name: buyer-discovery-intelligence
description: Turn a schema 0.1 company context and independently captured buyer answers into an evidence-linked buyer-question map, brand and citation findings, and a prioritized discovery brief. Use for prompt design, approved Treg collection, manual imports, interpretation, or repeat observations; do not simulate missing engine responses.
---

# Buyer Discovery Intelligence

Produce a private **Workflow 1 / Module 01 schema 1.0** run from the existing **Module 00 schema 0.1** pack. Keep company truth, actual answer observations, analyst interpretation and inspected source evidence separate. The six portable outputs are `buyer-prompts.csv`, `observations.jsonl`, `findings.csv`, `citation-opportunities.csv`, `discovery-report.md` and `run-manifest.json`.

Treg is the primary collection path when the user's agent has its authenticated connector. Saved captures and manual imports support the same offline workflow. Python processing does not access Treg, browse, purchase credits or generate answer-engine observations.

## Start with scope and existing evidence

1. Read all three Module 00 files: `company-profile.md`, `sources.csv`, `review-questions.md`. Preserve their version and claim/source IDs. Validate the pack locally when possible; do not re-enter it or silently change its schema. Approval recorded in a synthetic fixture is not real founder approval.
2. Confirm canonical identity, one offering/commercial motion, buyer role, market and language. Ambiguous identity blocks collection. For a draft or missing commercial fields, obtain targeted clarification or label an explicitly bounded exploratory scope; never invent founder approval.
3. Reuse existing captures before proposing new calls. Check available tools and files; do not assume access to another chat's connector or private artifacts.
4. Select a private run directory outside Git and a unique run ID. Raw captures, context and original observations are immutable. Keep revisions and new draws separately; do not overwrite history.
5. Select workshop or comprehensive configuration from [execution modes](references/execution-modes.md); these are settings of this same workflow. Read [question research](references/question-research.md) before writing final questions. Read [workflow](references/workflow.md), [file contract](references/contract.md), [collection](references/collection.md) and [interpretation](references/interpretation.md). Use the complete [quick start](../../docs/discovery-quickstart.md) for executable commands.

## Research and design prompts

Perform substantive research before final wording: derive two or three commercial seed topics from the existing context, inspect actual accessible buyer discussions and search-derived keywords/PAA/related results, and preserve exact evidence, retrieval dates, demand indicators and their limits. Qualify against ICP, differentiation and commercial objectives; search volume alone never decides selection. Follow the [research protocol and sidecar contract](references/question-research.md). Company documentation alone is not independent demand.

Workshop defaults to four questions (three unbranded, one branded) across ChatGPT and Gemini. Comprehensive defaults to the existing eight (two problem, two category, two constraint, two branded), expandable with configurable engines. Keep both discovery paths where relevant. A nondefault sample needs a recorded plan note. A valid lightweight Module 00 starter pack is permitted in workshop mode under an explicitly bounded exploratory scope; unambiguous identity and evidence standards still apply.

For every prompt record observed language/topic, source/time, any demand indicators and limitations, commercial relevance, selection rationale and wording provenance: directly-observed actual question, constructed-from-evidence, or inferred. Preserve strategic inferred questions honestly. Search-derived signals and estimates are not actual AI conversation demand; no compulsory AI-volume provider. If research is unavailable, record attempts and deliver an explicitly limited/inferred plan, not invented demand.

Review exact wording and priorities under the existing founder/operator authorization. Use stable IDs; operator delegation is not founder approval of each question. Remove target aliases/domain from unbranded questions. Freeze prompts, configuration and research pack before answering collection; changes require a new run. Do not send the private context to answering engines.

## Collect or import

**Already captured:** preserve the original complete capture file. Import it under a new observation ID, linked to its frozen exact prompt. Reusing a saved observation costs nothing and must not be described as a new live capture.

**Treg connected:** use only the exact fixed Cloro endpoints in the collection reference. Inspect their current catalog/settings, check balance, and confirm that the existing authorization covers the prompt list, endpoints, geography, parameters and total cost ceiling. If authorization is absent or insufficient, show the concrete proposed calls and estimated cost before requesting it. An earlier valid authorization need not be requested again. Make one call per authorized pair; no automatic retry, provider substitution or credit purchase. Save the complete request/tool envelope and actual measured cost/time privately. Never expose credentials or pass the company profile to the answer provider.

**Manual:** use the [manual capture template](assets/manual-capture.json). Ask the operator to submit the exact prompt in a separate answer-engine session and preserve the complete answer plus displayed URLs. Record only observed settings, session conditions and timestamps. Unknown metadata stays null. Explicitly distinguish a consumer web surface from an official model API. Do not claim the manual session was fresh/unpersonalized unless the operator actually verified those conditions.

When no answers are available, deliver the prompt plan and a blocked report with zero observations. Do not ask an analyst model to fabricate ChatGPT or Gemini responses. A follow-up UI form is captured data; never submit it automatically or treat its defaults as user answers.

## Interpret and investigate

Read complete text and Markdown together once, focusing findings on target presence, relevant competitors and their stated recommendation reasons, buyer criteria, material inaccuracies and commercial gaps. Do not individually classify every technology, publisher, image or incidental entity unless useful; the full raw record preserves them. Provider entity lists are candidates, not recommendations; missing extraction is not absence. Record actual supporting excerpts and separate vendor mentions, recommendations, conditional advice, integrations, publisher/source-only names, image labels and ambiguous aliases. Do not infer rank from list position. Compare branded claims with the existing Module 00 claim IDs and preserve unknown/disputed assessments.

Keep source records, citation-pill groups, ordinary Markdown links, images and manually displayed citations distinct. Inspect a bounded set of relevant cited pages where permitted, top three to five in workshop mode and a broader set in comprehensive mode. Save short relevant passages and provenance. If access is blocked, use a permitted snapshot or mark the URL uninspected/blocked. A snippet or citation is not a verified page finding or a causal explanation for a recommendation.

Write `findings.csv` and `citation-opportunities.csv` using the contract, then validate. After auditing an observation and its findings, record the analyst review with the `review` command. Scripts check structure, excerpts, references and counts; the analyst remains responsible for semantic interpretation, identity resolution and source relevance. A review marker is not founder approval, and missing/unreviewed findings are not brand absence. Do not treat automated validation as proof of facts.

## Report and hand off

Produce the separate one-page `intelligence-brief.md` (with printable HTML) from evidence-linked `brief-input.json`, alongside the detailed `discovery-report.md` and complete structured evidence. Follow the mode-specific display limits; never truncate saved original answers. Produce a concise decision brief with company/profile version, scope/date, exact completed/requested coverage, per-engine and per-class results, observed brands, cited-source limitations and up to three grounded opportunities. Use fewer when evidence is insufficient. Link observation, finding, evidence and claim IDs; label next actions as hypotheses, not completed fixes. Do not create a generalized visibility score or imply stable rankings from one draw.

Report successful, partial, failed, no-answer and no-citation states explicitly. Count a brand at most once per eligible successful unbranded answer. Branded probes, partial/failed captures and uncollected pairs do not enter that denominator. Preserve repeat IDs and surface/settings caveats; independent captures do not establish journey drop-off or longitudinal change.

Before local handoff, render the report and run `python3 scripts/discovery_intelligence.py validate --run PRIVATE_RUN --require-current-report`. This strict gate checks that the report, counts and input fingerprint match the current run. Default validation is appropriate before rendering and warns about stale derived reports. Re-render after importing evidence/captures, changing analyst CSVs or recording review; never hand-edit the generated report to bypass the check.

Return all six complete files plus the frozen research/configuration, one-page brief, raw evidence, phase timings and cost record and private raw/evidence references, executed validation results, unresolved limitations and the next decision. In chat, use downloadable files if available; otherwise provide separately named complete code blocks, one file at a time if needed, and exact private save instructions. Never claim to have written local files or executed a validator without doing so. Without command tools, label the strict report-currentness check unrun. Chat instruction parity is not an actual chat-runtime test.

This module ends at intelligence and evidence-backed hypotheses. Its validated run is the input to Workflow 2 and an explicitly authorized Workflow 3 coordinator. Return the completed stage to that coordinator when invoked as part of a connected cycle; standalone use stops at its review checkpoint. W1 itself does not modify websites, perform outreach, activate schedules or publish. Keep attendee data, private URLs, account/call IDs and live answer artifacts outside Git. Respect provider/engine terms and access controls; hosted capture retention and rendering fidelity may be unknown.

## Optional branded presentation

After the existing report/currentness checks, use [the shared report design system](../../docs/report-design-system.md) for owner-authorized private HTML/PDF presentation. Export saved evidence to a new outside-Git directory; never overwrite sealed historical reports or change evidence/decisions for layout. HTML embeds approved assets; PDF is optional. Text-only chat preserves canonical outputs and discloses unavailable rendering capabilities.
