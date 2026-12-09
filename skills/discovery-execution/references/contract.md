# Workflow 2 output contract 1.0

Additive contract; Module 00 schema 0.1 and Workflow 1 contract 1.0 remain unchanged. Standard-library helper: `scripts/discovery_execution.py`. UTF-8 Markdown, CSV (quoted where needed), JSON and JSONL; IDs local to source run. Semicolon-separated ID/path lists. Do not reuse an action ID for a different commercial action; retain rejected/blocked history. All paths are relative to this private run; no absolute, escaping or symlink asset/snapshot paths. Never upload private outputs to the toolkit repository.

## Directory

```
execution-manifest.json
upstream/                    # complete immutable W1 snapshot, including context/raw/evidence
action-plan.csv
evidence-register.csv
evidence/X001.txt             # supplemental short source snapshots
assets/A001-page-change.md    # substantive primary artifacts + declared companions
history/A001-r001/action.json # exact row/revision/fingerprint/archived asset hashes
history/A001-r001/assets/...  # previous work products, never overwrite
decisions.jsonl              # empty initially
execution-brief.md
execution-brief.html
```

Optional local `validation.json`, `timing.json`, `README.md`, archive/checksum receipts add review information; they are not substitutes for canonical integrity gates. Package every referenced file including `upstream/`, `evidence/`, `assets/` and `history/`; missing upstream files fail validation. Keep one private complete package for the existing Workflow 3 coordinator instead of rewriting source-run paths.

## Manifest (CLI managed)

`schema_version` = `1.0`; unique `run_id`; `company_id`, `source_workflow_1_run_id`, `source_profile_version`, `synthetic` and `exploratory` copied from validated W1. `source_ref` = `upstream`; `source_input_hashes` maps every snapshot-relative file to SHA-256. `mode` = workshop/comprehensive; positive `max_actions` (workshop ≤3); nonempty `scope`. UTC `created_at`/`updated_at`; integer `revision` increments on preparation. `budget_usd`/`actual_cost_usd` = 0 in this offline implementation. `stage_status` triage/blocked/awaiting-decisions; `errors` describes unusable input. `actions` maps action IDs to exact revision, fingerprint, asset hashes, decision state, dependency IDs, verification plan and `not-executed` execution status.

`evidence_register_sha256`, `decisions_sha256`, `prepared_input_hash`, `report_input_hash`, ordered `history` path/hash entries and `outputs` report-path/hash map are computed from actual bytes. Do not manually edit these to bypass an error. `history/*/action.json` archives the action row, revision, UTC preparation time, fingerprint, current asset path/hash map and archived path/hash map. Fingerprints include the complete row, declared asset bytes, referenced X records and dependency fingerprints. Upstream hashes guard source changes separately. Repeating prepare without changes preserves action revisions; manifest preparation count still advances. Hashes detect accidental divergence, not malicious rewriting of all records or factual truth.

## action-plan.csv

Exact header is included in the template. All fields are strings; required fields may not be blank except reference lists, dependencies, optional main/companion paths, submission/eligibility fields.

| Fields | Meaning |
|---|---|
| action_id | Stable `A001` etc |
| lane, priority | A/B/C; high/medium/low |
| title, commercial_objective, rationale | ≤14-word title; ≤30-word commercial objective; substantive selection rationale without fabricated scores |
| evidence_status | supported (inspected/supplied source), conditional, unverified |
| prompt_ids, observation_ids, finding_ids, opportunity_ids | Existing P/O/F/U IDs, with matching observation/prompt links; failed observations cannot substantiate actions |
| context_claim_ids, supplemental_evidence_ids | Existing C IDs and new X IDs; keep source C/S and W1 Q/E details intact inside upstream |
| target_locator | Exact target page/artifact/question scope; verified edits/pitches require exact inspected target page |
| proposed_deliverable, dependencies, owner_role, verification_plan | Concrete output, A-ID dependencies, responsible role, specific next test (concise enough for one-page brief) |
| preparation_status, artifact_ref, limitations | draft/ready_for_review/blocked; relative primary Markdown; explicit unknowns. Ready requires actual asset |
| claim_mode | verified-copy / conditional-copy / evidence-generation / investigation / external-pitch |
| supporting_artifact_refs | Semicolon list of relative companion asset paths; all are hashed/versioned |
| decision_request | ≤35 words identifying the actual decision needed |
| submission_channel, eligibility_evidence_ids | For external-pitch only: public URL and linked inspected X evidence containing it, with semantically verified eligibility |
| execution_status | `not-executed` only in this workflow |

Verified copy and pitches cannot be supported by unknown, inferred or disputed context claims. Conditional copy preserves those conflicts explicitly. Evidence status supported alone does not certify every draft claim; manual semantic review remains required. Main asset must identify the action and include Work product, Evidence, Claims to verify and Acceptance checks headings. No exhaustive entity analysis is required.

## evidence-register.csv

Exact fields: `evidence_id,locator,publisher,accessed_on,access_status,snapshot_ref,sha256,evidence_excerpt,limitations,attribution`.
- X IDs immutable; append a new ID to supersede evidence and update action linkage. Preserve prior source.
- `access_status`: accessed (operator actually inspected), supplied (received excerpt/snapshot), blocked, uninspected.
- Accessed/supplied requires actual ISO date, exact short excerpt contained in UTF-8 snapshot, source/limitations; supplied additionally requires attribution. A prior saved page remains dated prior evidence, never a fresh web fetch.
- Blocked/uninspected requires blank date, snapshot, hash and observed excerpt; put attempt date/reason in limitations. These rows cannot support page-content claims.
- JSON input uses these exact fields, all strings; `snapshot_ref`/`sha256` initially empty. `evidence --file` copies bytes and fills them. No snapshot for blocked sources. Register before actions refer to new IDs. Use supplemental evidence for new scoped snippets; original upstream references retain their meanings.

## decisions.jsonl and future handoff

Initially empty. Each actual decision has sequential `decision_id` D001, action_id, revision, fingerprint, timestamp with timezone, reviewer, reviewer_role (`founder|delegated-operator|synthetic-reviewer`), decision (`approve|revise|defer|reject`), scope=`asset-review-only`, actual authority instruction/reference, notes, previous_hash (null first; then SHA-256 of canonical previous JSON). Reviewer/authority must be real for real runs; synthetic reviewer only for synthetic source. Recording authority is not authentication.

Decision command requires exact current prepared revision/fingerprint; approval requires ready_for_review. Latest matching revision decision controls state; changed row/asset/link/dependency becomes awaiting-decision (blocked if preparation is blocked). Old decisions remain immutable and visible. No action removal after history exists: reject or block it. Never equate approval with permission to publish, with fulfilled prerequisites, or with an executed action. Workflow 3 consumes verification plans and records actual outcomes in its separate additive execution/verification ledger; W2 execution_status remains not-executed. The only implemented executor is a confined synthetic local copy; real external execution integrations remain unverified and require separate authority.

## Validation and manual fallback

`validate` checks full W1 currentness, source identity/hash inventory, CSV schema, source IDs, evidence excerpts/hashes, claim-mode minimum gates, safe asset paths, dependency cycles, action history, decision chain, derived states and current brief hashes. Nonzero CLI exit returns JSON with `status: blocked`, error and `external_execution: not-executed`. Structural PASS may have blocked action/stage; inspect states and limitations. It does not prove facts, semantic completeness, current production support, reviewer identity or external eligibility.

Chat-only operation must preserve every original source file and return complete named artifacts. With no hashing/CLI tools, label manifest and validation as UNSEALED / NOT RUN in a separate handoff note; leave computed values unknown rather than fabricate them. It is a provisional human-review draft, not a machine-valid contract. Save actual reviewer statements separately, then have a local operator register evidence, seal assets, record genuine decisions against the computed revisions and validate. Never relabel hand-calculated or unrun checks as passing.
