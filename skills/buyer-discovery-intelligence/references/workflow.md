# Workflow and run lifecycle

## Company context without re-entry

The three Module 00 files are the input contract. The offline initializer calls the existing schema 0.1 validator, reads identity/claims/source IDs and snapshots the canonical files plus available relative supporting files inside the pack into `context/`. Absolute, out-of-pack or unavailable local supporting files are not automatically copied; the manifest's `external_context_evidence` and report disclose those limits. A frozen source register is not a claim that every full source was preserved or inspected. The initializer does not revise the pack or convert its schema. Record the actual profile version and approval state, with explicit exploratory scope for drafts or incomplete commercial context. Ambiguous canonical identity is a blocker even in exploratory mode.

Use the profile to design and interpret observations. The answering engine receives only the frozen exact buyer prompt. Branded probes may name the approved brand in their own prompt; they still do not receive the complete private profile.

## Research before draft prompts

Use [question research](question-research.md) to record context-derived seeds, actual research attempts/signals, demand limitations and qualification before final wording. Freeze the private research pack with the prompt plan. The [execution modes](execution-modes.md) are configurations of these same operations; workshop defaults to3unbranded+1branded, comprehensive to6+2. Record a rationale for any overridden sample.

## From draft prompts to frozen run

Draft `buyer-prompts.csv` in a private planning directory using the header template. Review the question set and set `review_status` to `reviewed` only after actual operator review. Give every question a commercial rationale and existing context claim IDs. `evidence-derived` questions need existing source references; inferred questions must say so.

The comprehensive eight-question default is a sample plan, not measured demand:

| IDs | Class | Stage | Design intent |
|---|---|---|---|
| P001–P002 | unbranded | problem | Two distinct pains or use cases in the approved buyer's language |
| P003–P004 | unbranded | category | Category discovery and shortlist selection |
| P005–P006 | unbranded | constraint | Relevant buyer constraints without target or competitor brand names |
| P007 | branded | brand-factual | What the named product does; compare answer claims with context |
| P008 | branded | brand-criterion | Whether the named product fits one specific buying criterion |

The initializer freezes the prompt CSV and context hashes. Existing IDs are stable. Do not edit the frozen prompt file, immutable observation files or raw files. To change/add questions, fork the run with a reviewed replacement CSV and a new run ID. Keep unchanged prompt IDs/text; changed wording is a new prompt ID. The new run retains prior-run provenance and starts with no observations; old observations remain in their original run.

## Capture and incremental import

Keep new incoming capture files in a private inbox. One capture file corresponds to one exact prompt/engine observation. Import each once with a unique observation ID such as `O001`. The import stores immutable raw bytes with a SHA-256 hash and an immutable normalized observation, then updates the aggregate `observations.jsonl` and manifest. Duplicate IDs or identical raw payloads are rejected rather than counted twice.

A later independent draw of the same prompt gets a new observation ID and incremented `repeat_index`; its request is separately authorized when paid. A failed request remains an observation and is never replaced silently. Importing a previously collected failure does not authorize a retry.

The analyst edits only the interpretation CSVs and permitted planning inputs. After every import or interpretation change, run the validator before rendering a report. After actually auditing an observation and its interpretation, record that work with `review --run PRIVATE_RUN --observation-id O001`. This is an analyst review marker, not founder approval. Reports distinguish review coverage; missing/unreviewed findings must not become brand absence. Reports are derived views: each render preserves a revision and updates `discovery-report.md`. Final handoff requires `validate --run PRIVATE_RUN --require-current-report` after rendering; it rejects stale report/input fingerprints or counts and direct report edits. Default validation can be used before rendering and warns about staleness. Retain the raw evidence and frozen inputs; a current report alone is not a reproducible record.

## Inspect sources without inventing access

1. Pick relevant recurring cited pages, distinguishing them from image assets and source-only metadata.
2. If browsing is permitted, actually inspect the page and record access date, publisher and a relevant passage. Save a local text snapshot privately; do not include credentials or personal data.
3. If browsing is unavailable, accept only a permitted supplied snapshot with honest provenance. Register it as `supplied`, not `accessed` by the agent.
4. Register the snapshot using the `evidence` command, then reference its evidence ID in the source row. The row's URL must match the registered evidence URL after conservative canonicalization.
5. When neither access nor a permitted snapshot exists, use `blocked` or `uninspected`, empty evidence, `target_presence: unknown`, and an explicitly unverified investigation hypothesis. Do not claim the target is absent from an uninspected page.

## What can be claimed

The outputs describe this sample and these capture conditions. Preserve differences across engines, consumer UI versus API, manual versus connector collection, dates, model/session unknowns, requested markets and verified geography. A successful format check confirms integrity and references; it does not establish company identity, human approval, factual accuracy, provider terms, representativeness or causation.

The first real-company pilot is a separate gate from software validation. It needs an actually reviewed company pack, approved prompt set and budget, actual collection, source review and human interpretation audit. Synthetic fixtures and the two prior smoke-test captures do not establish participant readiness.
