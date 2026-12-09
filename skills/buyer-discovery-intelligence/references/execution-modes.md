# One workflow, two execution configurations

Both modes consume the same Module 00 schema 0.1 files and use the same research, freeze, capture, import, finding, evidence, review and report operations. Neither requires a database, UI, scheduler or proprietary orchestrator.

| Component | Workshop | Comprehensive |
|---|---|---|
| Context | Lightweight valid starter pack permitted; explicit exploratory draft scope | Comprehensive, preferably founder-approved context |
| Question research | Focused evidence collection from 2–3 seeds | Broader buyer and demand research |
| Default questions |4: three unbranded, one branded |8: six unbranded, two branded; expandable |
| Engines | ChatGPT and Gemini by default | Configurable via --engines |
| Default observations |8 |16 or more |
| Analysis | Relevant vendors, recommendations/reasons, criteria, positioning, material inaccuracies and gaps | Deeper investigation where commercially useful |
| Citation inspection | Top 3–5 relevant pages | Broader investigation; begin with 5–8 |
| Founder output | One-page intelligence brief | Executive brief plus complete detailed evidence |
| Execution target |5–8 minutes end to end; **not guaranteed** | Depth-led, measured per run |

Use `init --mode workshop --research PRIVATE_RESEARCH_DIR` or `--mode comprehensive`. Defaults are sample plans, not forced quotas: a narrower/manual or expanded plan needs `--plan-note 'reason'`; the actual questions/engines/denominators remain explicit. Omitting --mode keeps historical schema 1.0 runs and commands compatible, but is a legacy path without the new research/brief gates. A starter pack must still pass schema 0.1 and establish unambiguous brand/domain. Use `--exploratory --scope` for draft or incomplete commercial context; do not fill unknowns to satisfy a workshop deadline.

Initialization freezes `workflow-config.json` and `research/question-research.json` plus declared raw snapshots. The manifest records this optional version 1.0 extension. Existing six files and IDs remain the downstream interface; consumers can additionally inspect the research/config/brief artifacts. Forking preserves provenance; changed prompts need new IDs and an updated research pack via `fork --research`. No old capture is silently rerun.

## Focus and one-page output

Read the whole answer, but write findings only for the target, commercially relevant competitors/recommendation reasons, buyer criteria and material brand claims. Leave incidental frameworks, databases, publishers, images and UI entities in the original observation unless they affect a commercial decision. Entity arrays are not a work queue. Make target assessment explicit for each successful unbranded answer, including a justified absence/unknown row, so omitted analysis cannot become absence. Use the existing classification distinctions for any entity you do analyze; a missing row is not a negative finding.

Edit `brief-input.json` after analysis: `discoveries` (up to 3 items), `commercial_meaning` (up to 2), `priorities` (up to 3), and additional `limitations` (up to 45 words). Each item has text (1–30 words), finding_ids, source_ids and optional context_claim_ids arrays. It must cite an existing F or U record; exact excerpts and substantive caveats belong in the structured evidence. Statements and next actions still require semantic review; reference validation alone is not truth.

`report` generates `intelligence-brief.md` and printable self-contained `intelligence-brief.html`, capped at 550 words, plus the existing `discovery-report.md`. The brief answers what we discovered, evidence, commercial meaning and next actions. HTML uses A4 print styling without remote resources; physical pagination depends on the renderer. Markdown is the portable baseline. Both are archived and protected by strict report-currentness checks. Do not hand-edit generated output; change analyst inputs and re-render.

Workshop detailed reports display at most 20 findings with short display excerpts and five source candidates. Full CSV findings, exact excerpts, complete answers and all source layers remain unchanged. Comprehensive reports retain exhaustive detailed output when needed. The short brief is a separate founder deliverable, not a replacement for downstream evidence.

## Safe concurrency and timing

The offline CLI never calls providers. An external agent/orchestrator may collect independent requests concurrently only within available provider/account limits and the authorized worst-case reserved budget. Freeze first, save each result independently, then serialize imports into the run (single writer). Catalog prices and account balance are preflight; provider response limit headers, if exposed, are runtime evidence. Treg may not expose the underlying plan's limit. Start at one request in flight when unknown; a bounded operator-selected concurrency test must document the unverified limit and cap. Never claim measured success proves the account's general limit. Do not automatically retry a 429, timeout or failure, and do not substitute providers.

Reserve each in-flight call's maximum cost before dispatch. If pricing is variable, explicitly cap rows/pages and include minimum charges. On unknown cost or refusal, stop dependent paid work, preserve in-flight results and reconcile existing calls through a free result lookup. Do not launch further paid work until the cap can be established. Budget includes research and answers. Concurrency does not authorize additional observations.

Do not repeat company research, duplicate topic research already available, classify incidental entities, or perform repeated full analytical passes. Do one focused complete-answer review and a targeted audit of counts, key recommendations, inaccuracies and top priorities. Source inspection is bounded by relevance rather than every URL. Reuse permitted existing snapshots with their original provenance; a repository source is not access to the deployed URL. Where blocked, use a legitimate connected search/source capability or leave explicit verification work for later; no bypass or invented page facts.

Record actual start/end/elapsed for: question research and qualification; prompt preparation; answer collection; analysis and citation investigation; report generation; validation and packaging. Use wall time, not summed overlapping call times. Keep engineering/setup and any prepared-data phase separate. Include approval wait/operator work rather than hiding it; show excluded periods explicitly. Compare an end-to-end measured run against the 5–8-minute target and report a miss honestly. Stage budgets are planning aids, not success criteria that waive evidence.

## Platform-neutral handoffs

| Step | Input → output | Gate / failure state |
|---|---|---|
| Scope + research | Existing context + authorized sources → private research pack | Identity resolved; research status/limits explicit; unavailable research is not invented demand |
| Qualify/freeze | Research + reviewed wording → prompts/config/frozen research/manifest | Exact wording, provenance and mode sample validated; approval scope recorded |
| Collect | Frozen prompt/engine plan + budget → immutable inbox envelopes | One actual result per authorized pair; failure retained; no auto-retry |
| Import | Saved envelope → normalized observation + raw hash | Existing CLI validates exact prompt, engine, status and uniqueness |
| Analyze/inspect | Context + full observations → findings/source rows/brief input | Commercial relevance, exact support, honest access and unknowns |
| Review/report | Audited inputs → detailed evidence + one-page brief | Review markers and strict current-report validation |
| Handoff | Complete private run + timing/cost/validation → owner review | No automatic publication or Workflow 2/3 execution |

A local assistant can execute the CLI; ordinary ChatGPT/Claude can follow the self-contained bundle and save the same files manually. Without command tools, label structural/hash/currentness checks unrun. An orchestration platform can call these same boundaries, persist private files and enforce budgets; credentials belong in its connector, never files or prompts. Platform-specific capabilities must be verified in the actual participant runtime; see [Grok Bot deployment](../../../docs/grok-bot-deployment.md) for the bounded owner-confirmed interactive checks and one successful scheduled live test; long-term recurrence remains unverified. This W1 recipe produces a validated stage for the existing Workflow 2/3 contracts. Connected operation uses the discovery-automation skill under actual policy; this recipe does not authorize schedules, external operations or attendee processing.
