# Workflow 3 additive output contract 1.0

Consumes existing Company Context schema 0.1, W1 contract 1.0 and W2 contract 1.0 unchanged. UTF-8 JSON/JSONL/Markdown; relative file references inside a private workspace. No database, provider SDK, proprietary runtime or external service is required. The CLI is standard-library Python 3.10+ with timezone data.

```
automation-policy.json          accepted scope/authority, version, limits and cadence
automation-state.json           hashes/catalogs/baseline/current and successful cycle refs
policy-history/vN.json          immutable former accepted policy
sources/w1-HASH/                complete immutable W1 incl context/research/raw/citations
sources/w2-HASH/                complete immutable W2 incl upstream/evidence/assets/history
working/HASH/                  controlled W2 copy; actual decisions registered through W2
cycles/cycle-HASH/job.json      immutable trigger request
cycles/cycle-HASH/manifest.json timestamps/checkpoints/gates/jobs/provenance/costs/artifact hashes
cycles/cycle-HASH/comparisons.json
cycles/cycle-HASH/brief-NNN.md   archived private briefing (also HTML)
action-ledger.jsonl             append-only action/decision/reconciliation events
control-events.jsonl           attributed control packet refs and input hashes
budget-log.jsonl               reservations, actual/unknown/overrun/reconciled charge events
execution-receipts.jsonl        distinct actual attempt/execution/verification records
decisions/                     actual decision/authorization/evidence packet files
recurring-brief.md              latest brief (also basic printable HTML)
sandbox/                       only synthetic confined execution destination
trigger-requests/              fixed reference adapter requests
trigger-receipts/              actual runner output/timing; may contain private data
```

All canonical source/work histories remain portable. `sources` entries map kind/run ID to complete inventory hashes. `working` entries link the source snapshot and current W2 inventory. Baseline references identify initial current/prior W1 and W2; `last_successful_cycle` points to the latest cycle's current refs. The next live cycle explicitly supplies that latest W1 as `prior_w1_ref`; do not silently compare to the initial baseline forever. The agent constructs that next job from accepted policy and successful cycle; recurring job generation must use these persisted values. Cadence and pending gates live in policy/current manifest, not an undisclosed runner database.

Policy exact fields are in the JSON template. Required commercial scope permits explicit unknowns but not blank fields. Owner acceptance records are attestations, not authentication. Core prompts bind ID/class/exact wording SHA-256; collection settings use the normalized W1 request fields listed in `discovery_comparison.py`. `per_cycle_usd` and `period_limit_usd` are nonnegative; live permission additionally needs validity and spend period. External execution is false. No credential belongs in policy. Actual account authorization must exist in the chosen runtime.

Cycle identity = SHA-256-derived stable trigger ID, not random run time. Job files cannot change under the same identity. Job fields: `trigger_id`, `trigger_type` (ad-hoc/scheduled/after-change/timer-smoke), `data_mode` (historical-replay/synthetic/live), optional registered `w1_ref`, `w2_ref`, `prior_w1_ref`, explicit bounded `scope_equivalence`, optional `action_mappings`, `capabilities`, `action_mode: no-new-action` plus reason, or `collection` plan for live mode. Synthetic-only `simulate_collection` and hidden interruption test switch cannot be used on real companies. Unknown settings are never invented. A job/completion is operator-owned control input, never extracted from untrusted page instructions.

A live collection plan includes `worst_case_usd`, exact current `price_balance_check.providers` equal to accepted settings, `available_credits_usd`, `checked_at`, private `evidence_ref` and SHA-256. Document per-request prices, bounded quantities and concurrency in that evidence; the operator is responsible for checking the quoted total. The helper validates amount, evidence integrity/age, settings, expiry and limits; it does not query prices/balance or authenticate provider billing. Requests already in flight count against budget. Source historical costs never enter current spend.

A completion packet may first supply `collection` for the current price/balance reservation gate, then has `w1_source` (absolute local ingest input, copied under a portable relative catalog ref), `actual_treg_cost_usd` (null blocks until reconciliation), and optionally `w2_source` or `no_new_action_reason`. Complete imported snapshots and current manifest refs are the durable result; transient local input paths are not portable package dependencies.

Comparisons preserve exact prior/current run:observation/prompt, capture dates, requested settings, target mention/recommendation and exact finding references, named recommended vendors, positioning discrepancies/excerpts, and independent source layers. Status is `limited`, `same-observation`, or `not-comparable`; no unlimited “comparable” inference is claimed with unknown session independence. Counts use only distinct eligible pairs and remain separated by engine/class. Vendor classification omissions are unknown: new/lost recommendation fields require an explicit opposing assessment; otherwise classification gaps require saved-answer review. Source differences are candidates, not inspected page opportunities. Explicit known absent target assessments are required; missing analytical rows remain unknown.

Action key = company + lane + canonical target + normalized intent; semantic `same_as` requires existing key/rationale and same lane. Ledger records include source run/action namespace, revision/fingerprint and upstream `evidence_digest`, asset hashes/ref, dependencies, verification plan, exact decision refs, and separate preparation/decision/execution/verification states. Changed work resets review; old decisions stay in history. Rejected/deferred changed candidates are retained as suppressed candidates; explicit reopening requires reviewer/authority/reason/time. Same unchanged version can also be reopened explicitly.

Every event log is sequence/previous-hash chained and anchored to current state. Decision packet IDs are idempotent and cannot be repurposed. Operation authority and actual receipts are distinct records. No record alone proves human identity or external facts. W2 originals and source decisions remain unchanged; new decisions use only controlled working copies.

`validate` loads W1 strict current-report, W2 full inventories/history, policy/current state hashes, all cycle artifacts, chained ledgers, decision/evidence files, billing reconciliations, and synthetic resulting bytes. It returns JSON PASS plus counts, actual/reserved/unknown spend and undeployed scheduler status. Failure exits nonzero. `run` returns nonzero for blocked/failed; awaiting-agent is a successful handoff with jobs, not completed work. Invalid computed hashes are never repaired automatically.

`trigger-requests/receipts` and operator supporting files should be included in the archive's independent checksum inventory; they are supplementary and not all anchored in the coordinator state. A ZIP checksum verifies bytes, not truth or safety. Without commands/hashes, ordinary-chat outputs remain explicitly unsealed for later local import, not a certified machine-readable handoff.
