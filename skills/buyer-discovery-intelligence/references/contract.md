# Module 01 file contract — version 1.0

Module 01 version 1.0 consumes Module 00 **schema 0.1 without modification**. Use UTF-8, standard CSV quoting, JSON null for unknown structured metadata, ISO dates/timestamps with timezone for captures, and semicolons between multiple IDs in CSV cells. CSV metadata values are trimmed, but `exact_prompt`, `evidence_excerpt` and `evidence` preserve surrounding whitespace as part of their exact content. Do not silently tidy those fields after freezing or quoting evidence. Empty CSV fields mean not supplied/not applicable where allowed; do not turn them into invented evidence. Stable IDs are case-sensitive. Keep all six output files together in the private run directory.

## Files and ownership

| File | Purpose | Editing rule |
|---|---|---|
| `buyer-prompts.csv` | Reviewed exact prompt plan and provenance | Draft before init; frozen afterward |
| `observations.jsonl` | One normalized observation per JSON line | Generated from immutable imports; never hand-rewrite captured facts |
| `findings.csv` | Analyst brand/claim interpretation with exact excerpts | Analyst editable; validate after changes |
| `citation-opportunities.csv` | Candidate/inspected URLs, evidence and next hypotheses | Analyst editable; no fabricated inspection |
| `discovery-report.md` | Current human-readable derived brief | Render from validated files; prior renders retained |
| `run-manifest.json` | Version, scope, frozen input integrity and run provenance | CLI managed; never hand-change hashes to bypass validation |

Additional private artifacts include copied `context/`, immutable `raw/` captures, immutable per-observation records, registered source snapshots and report revisions. Do not move a partial set and claim reproducibility. The initializer/importer records hashes and references; no raw source is overwritten. Templates are starting material, not evidence or valid completed output. The empty observations template means **no observations collected**.

Context integrity covers the three canonical Module 00 files and available relative supporting files located inside the supplied context pack. Absolute, out-of-pack or missing local support files are not copied automatically. Their source IDs, locators and limitations are recorded in `run-manifest.json` under `external_context_evidence` and disclosed in the report. That field participates in report fingerprints. Frozen source-register excerpts do not establish that complete external source material was archived or inspected; obtain permitted material separately where needed.

## buyer-prompts.csv

Exact header:

```csv
prompt_id,exact_prompt,product,persona,target_market,language,stage,prompt_class,buyer_constraint,priority,priority_rationale,evidence_kind,context_claim_ids,evidence_refs,review_status
```

| Field | Rule |
|---|---|
| `prompt_id` | Stable `P001`-style ID. Preserve unchanged IDs/text across reruns. |
| `exact_prompt` | Complete text actually sent; no target aliases/domain in unbranded prompts. |
| `product`, `persona`, `target_market`, `language` | Chosen commercial context, separate from provider-observed metadata. Explicit exploratory unknowns require a narrow scope. |
| `stage` | `problem`, `category`, `constraint`, `brand-factual`, `brand-criterion`, `comparison`. |
| `prompt_class` | `unbranded`, `branded`, `competitor-comparison`. Keep class/stage consistent. |
| `buyer_constraint` | The stated constraint or honest indication that no added constraint is used. |
| `priority` | `high`, `medium`, `low`; explain it in `priority_rationale`. No false numerical precision. |
| `evidence_kind` | `inferred` or `evidence-derived`. Scenario inference is not observed demand. |
| `context_claim_ids` | Existing Module 00 IDs, e.g. `C004;C018`. |
| `evidence_refs` | Existing Module 00 source IDs (`S001`) or frozen Workflow 1 research IDs (`Q001`); required for evidence-derived prompts. Q IDs resolve in research/question-research.json, without modifying Module 00. |
| `review_status` | `reviewed` only after real operator review; initialization requires reviewed prompts. |

Comprehensive defaults to six unbranded plus two branded; workshop defaults to three unbranded plus one branded. See [execution modes](execution-modes.md) and [question research](question-research.md). A smaller scoped run is allowed and must report its coverage. Keep any demand indicators and their provenance/limitations in the research sidecar, not unqualified prompt columns. Do not add estimated demand/volume columns or imply that priority equals search frequency. Supply additional target aliases with `--alias` when initializing; automated alias checks complement human review, not complete semantic detection.

## observations.jsonl

Each line is a JSON object. The normalizer preserves returned data without inferring recommendations. The importer binds the exact frozen prompt, class/stage/market and private raw reference/hash. Primary fields are:

| Group | Fields and meaning |
|---|---|
| Identity | `observation_id`, `prompt_id`, `exact_prompt`, `repeat_index`, `turn`. Local IDs are not provider session IDs. |
| Outcome | `status`: `success`, `partial`, `failed`, `no-answer`; `error`; `no_citations`. Explicit failures may retain text/HTML/scalar error payloads in `provider_error_body`; these are not answers. Success/partial needs actual nonempty text or Markdown. |
| Provenance | `capture_mode`, `engine`, `surface`, `surface_provenance`, `provider`, `endpoint_id`; Treg additionally identifies its gateway. |
| Time/cost | `captured_at`, `capture_time_provenance`, `provider_captured_at`, client start/finish where available, `elapsed_ms`, `cost_usd`. Null means unavailable. A replay is not newly billed collection. |
| Conditions | `model`, `language`, `requested_geography`, `capture_location`, `location_provenance`, `requested_search_mode`, `search_mode`, `session_mode`, `session_id`, `personalization`, `limitations`. |
| Complete answer | `raw_answer`, `markdown`, `follow_up_form`, `hosted_html_url`, provider result/map metadata where returned. A URL does not establish downloaded HTML. |
| Distinct link layers | `provider_sources`, `citation_pills`, `markdown_links`, `image_links`, `displayed_citations`, `retrieved_links`. Preserve arrays and their original fields rather than flattening them. |
| Entity candidates | `provider_entities` is the returned extraction or null. It is not a findings list or absence signal. |
| Integrity | Immutable capture reference and SHA-256, plus normalized record references in the manifest. Do not edit a captured observation. |

For Treg imports, `surface` is **provider-described web capture**, not independently observed UI. Requested country is not verified location. ChatGPT's requested search setting is distinct from actual `search_mode`; Gemini has unknown search execution. Model null/absent stays unknown. `captured_at` is labeled client return/start time when available, not provider capture time. `session_mode` records a standalone request with unknown upstream freshness; `gateway_call_id` must not populate `session_id`.

For manual imports, engine/surface/time and conditions are operator-declared. Unknown conditions remain null. `displayed_citations` may contain operator-supplied displayed links, still unverified as source support. For Treg, displayed citations are not inferred from source or pill arrays. `no_citations` reports absence across supplied citation/link layers; image links alone are not citations supporting prose.

Every normalized link row receives an observation-scoped ID, independent of provider grouping/position:

| Prefix | Layer | Example |
|---|---|---|
| S | Provider source | `O001:S001` |
| C | Citation pill | `O001:C001` |
| L | Ordinary Markdown link | `O001:L001` |
| I | Image link | `O001:I001` |
| D | Manual displayed citation | `O001:D001` |
| R | Explicitly exposed retrieved link | `O001:R001` |

Retain provider `citationPillId` and `position` as raw fields. They are not unique citation IDs or ranks. Canonical inspection URLs remove fragments and known tracking parameters conservatively; original queries/anchors remain in the captured record.

## findings.csv

Exact header:

```csv
finding_id,observation_ids,prompt_ids,brand,entity_type,mention_scope,mention,recommendation,explicit_rank,evidence_field,evidence_excerpt,citation_refs,context_claim_ids,claim_assessment,interpretation,uncertainty
```

Use stable finding IDs `F001` onward and existing observation/prompt IDs. `brand` identifies the resolved entity, or records an ambiguous name with uncertainty. `entity_type` is `vendor`, `integration`, `publisher`, `image` or `ambiguous`; `mention_scope` is `answer`, `source-only` or `ui`.

`mention` is `yes`, `no` or `unknown`. `recommendation` is `yes`, `no`, `conditional` or `unknown`. Do not turn citation-only names, integrations, UI defaults or ambiguity into vendor recommendations. `explicit_rank` is empty or a positive integer supported by explicit rank wording; order alone is insufficient.

`evidence_field` is `raw_answer`, `markdown`, `provider_sources`, `citation_pills`, `retrieved_links` or `follow_up_form`. `evidence_excerpt` must be an exact excerpt present in that field for every linked observation. Retrieved-link evidence is source-only metadata, never proof of a displayed citation or recommendation. `citation_refs` contains existing observation-scoped row IDs, separated by semicolons. `context_claim_ids` references existing Module 00 claims.

`claim_assessment` is `not-checked`, `consistent`, `mismatch`, `disputed` or `unknown`; all except `not-checked` require context claim references. Explain the actual reasoning and limitations in `interpretation`/`uncertainty`. An excerpt/reference check does not prove the analyst's semantic conclusion.

## citation-opportunities.csv

Exact header:

```csv
source_id,url,source_type,access_status,accessed_on,observation_ids,mentioned_brands,target_presence,evidence,evidence_ref,limitations,opportunity_hypothesis,priority,priority_rationale,next_action,finding_ids,context_claim_ids
```

Use distinct source-opportunity IDs `U001` onward, actual cited URLs and linked observations. This namespace is separate from the Module 00 `S001` register. `source_type` is an analyst description, not a guessed classification from a hostname. `access_status` is `uninspected`, `blocked`, `accessed` or `supplied`.

For `accessed`/`supplied`, register an actual local snapshot using evidence ID `E001` or similar; put that ID in `evidence_ref`. The registered canonical URL must match this row, and the exact `evidence` excerpt must exist in the snapshot. Record real `accessed_on` date and limitations. `supplied` attributes the source snapshot to its supplier; it does not claim agent browsing.

For `uninspected`/`blocked`, leave evidence/evidence_ref and mentioned_brands empty, `accessed_on` empty or `unknown`, and `target_presence` unknown. Do not claim known page content. `target_presence` is `unknown`, `present` or `absent`; absence claims require sufficient inspected text and scope limits. `mentioned_brands` is semicolon-separated analyst evidence, not a list copied blindly from source titles.

An `opportunity_hypothesis` needs a rationale, `priority` (`high`, `medium`, `low`) and concrete `next_action`. Link supporting finding IDs and existing context claim IDs. A blocked-page investigation may be a clearly unverified next step, but must not claim an observed content gap. Reports should elevate only evidence-supported opportunities and show fewer than three when appropriate.

## Report, manifest and validation

The report records the exact sample, profile version, capture provenance, coverage/statuses, denominator definitions, named candidates/recommendations, source inspection coverage and evidence-backed hypotheses. Its bounded candidate inspection queue groups URLs by canonical page while retaining distinct link layers and observation/row references. The queue is a research aid, not evidence of page access or support. Missing/failed/partial observations are not absences. Branded probes remain separate. Raw observations and referenced findings support the existing Workflow 2 preparation and Workflow 3 coordination contracts. W1 itself does not execute external actions or activate schedules.

The manifest is managed by `init`, `import`, `evidence`, `review`, `fork` and `report`. It records schema version 1.0, run/company/profile identifiers, scope and exploratory/synthetic status, frozen prompt/context integrity, configured engines, observation/evidence references, provenance and derived run state. `reviewed_observations` records explicit analyst review, not founder approval. Mark an observation reviewed only after reading its whole answer/citation record and auditing its findings; unreviewed or missing findings are not brand absence. Use the generated manifest as authoritative for an actual run. The manifest template illustrates a blocked empty plan and must not be passed off as a successful run.

Run `python3 scripts/discovery_intelligence.py validate --run PRIVATE_RUN` before rendering. Default validation permits this preparation stage and warns when derived reports are stale. Each render records an input fingerprint. After rendering, the final handoff gate is `python3 scripts/discovery_intelligence.py validate --run PRIVATE_RUN --require-current-report`: it requires the current report and counts to match all current inputs. Changes to captures, evidence, analyst CSVs or review markers require re-rendering. Editing the current report bytes directly is rejected; update the appropriate analyst input and render a new revision instead.

A validator failure is not permission to edit hashes, erase failed observations, infer missing metadata or reclassify uncertain evidence. Correct analyst-owned interpretation or create a new run for changed inputs. Report the actual automated/manual checks and unresolved limits; structural validity does not establish truth, approval, source access, terms or measurement reliability. If commands are unavailable, say the automated strict handoff check is unrun.

## Optional research/mode/brief extension — version 1.0

The six-file schema 1.0 headers and Module 00 schema 0.1 remain unchanged. New mode runs additionally freeze `workflow-config.json`, `research/question-research.json` and its declared artifacts. The manifest stores `workflow_config`; these fields and research hashes participate in current-report validation. Legacy runs without the extension remain readable and valid without migration. Do not strip extension metadata to bypass its gates.

`brief-input.json` is analyst editable, with bounded evidence-linked statements. `intelligence-brief.md` and `intelligence-brief.html` are generated, archived and hash/currentness checked together with the detailed report. A brief edit requires re-rendering; direct generated edits fail validation. Mode limits affect presentation and analytical focus, never raw capture preservation or the availability of exhaustive comprehensive output. See the two linked contracts above for full fields, provenance categories and platform-neutral boundaries.
