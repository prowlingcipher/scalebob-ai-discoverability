# Buyer-question research and qualification

Research precedes final wording in both execution modes. Reuse the current Module 00 schema 0.1 pack; do not repeat company research or rewrite its sources to insert keyword data. Identify one product, ICP, meaningful problems/use cases, differentiation and commercial objectives. Turn these into two or three seed topics. Company positioning establishes relevance, not independent demand.

## Focused process

1. Check existing dated research and permitted first-party questions before spending. Record what can actually be accessed. Select seeds for commercial relevance, including a problem-led topic rather than only product categories.
2. Gather independent signals: actual public/customer questions where accessible; related keywords; PAA/related searches; organic results; available provider demand indicators. A search-result title or snippet about a forum is a search signal until the actual discussion or permitted supplied record is inspected.
3. Preserve complete original responses/snapshots, retrieval time, source/locator, request/settings, actual cost and limitations. Record unsuccessful research too. Do not infer zero demand from missing/not-found data. A provider's numeric zero is a reported estimate, not proof no buyers ask.
4. Qualify a small candidate set against ICP fit, problem/use-case fit, differentiation, commercial intent and objective relevance. Reject noise, wrong product categories, consumer intent and duplicates. Keep rejected signals and a short reason in the private research notes; no need to produce an analytical row for every returned keyword.
5. Construct realistic developer/buyer language from selected evidence. Preserve an exact actual question only where useful. Do not add unverified conditions as though a buyer supplied them. Keep strategically important inferred scenarios, with an explicit rationale and evidence gap. Do not optimize solely for volume or CPC.
6. Review/freeze the final wording with the authorized operator. The owner may delegate this review. An operator review is not individual founder approval of every prompt. Freeze the research pack alongside the prompt CSV before collecting answers.

## Treg research adapters, not compulsory dependencies

Recheck catalog, balance and authorization before every new paid batch. The following prices were inspected on 2026-12-09; they are not future quotes or spending permission.

| Fixed endpoint | Request essentials | Cost and bound |
|---|---|---|
| `serpstat.google.keywords.ideas` | JSON-RPC body: method `SerpstatKeywordProcedure.getRelatedKeywords`, id, params with keyword, se such as `g_us`, page 1, **size 10** | $0.0005 per returned keyword; default size 100 is unsafe for a small budget; no-ideas minimum 1 keyword credit |
| `serpstat.google.keywords.volume` | Method `SerpstatKeywordProcedure.getKeywordsInfo`, id, params with small explicit keywords array and se | $0.0005 per keyword found; not_found free, all-not-found minimum 1 credit. Use only when ideas do not supply useful coverage/metrics. |
| `cloro.google.serp.organic` | query, gl, hl, device, **pages 1**; omit premium includes | $0.002 per successful single page. AI Overview/PAA AI Overview and additional pages cost extra. Ordinary PAA/related-search fields may be absent. |

For Serpstat pass the JSON-RPC envelope as the tool's request body (`params` may relay that full body); its nested `params.size` is the billing dial. Reserve the worst-case capped rows before dispatch. A single volume batch can test strategically important terms missing from related ideas; record that need. Never purchase credits, retry automatically or substitute a routed provider. Reconcile missing responses with free stored-result retrieval, not another paid draw.

Search-derived indicators describe the provider's Google database/period/method, often with incomplete sampling or update details. They are not observed AI questions, exact buyer counts or conversion intent. Preserve the returned field name, unit, geography, period (unknown if absent), methodology and uncertainty.

Catalogue investigation found no verified actual-user AI-question dataset in the inspected Treg results. Answer scrapers execute our supplied prompts; they do not expose historical user conversation demand. Recheck capabilities when relevant without assuming such a source exists. DataForSEO's AI-keyword volume estimate is derived from search-related signals, **not actual observed ChatGPT conversation volume**. It is optional, requires its own verified methodology/cost/authorization, and is not a dependency of either mode. Licensed/consented question datasets may be imported if origin, collection method, scope and limitations are documented; do not claim universal demand.

## Additive research pack, version 1.0

Supply `--research PRIVATE_RESEARCH_DIR` with `question-research.json` and relative evidence files. This is an additive Workflow 1 artifact; Module 00 and the six schema 1.0 output headers remain unchanged. `buyer-prompts.csv.evidence_refs` accepts registered `Q001` research IDs as well as existing context `S001` IDs. The original `evidence_kind` stays `evidence-derived` or `inferred`; the sidecar gives the more precise distinction.

Required top-level fields:

- `version`: `1.0`; `status`: completed, limited or blocked; `coverage_limitations`: substantive explanation.
- `seeds`: topic, existing context_claim_ids array, commercial rationale.
- `attempts`: source, status (accessed/supplied/blocked/failed/unavailable), outcome; optional relative artifact for each original receipt. Declared artifacts are frozen too.
- `signals`: selected/qualified observed records with the fields below. Empty is allowed only for a limited/blocked record; do not invent signals to pass validation.
- `selections`: exactly one record per selected prompt, including inferred/branded prompts.

Signal fields: `signal_id`, `kind`, `observed_text`, `source`, `locator`, `retrieved_at` (timezone-aware), `access_status`, `artifact`, `limitations`, `demand_indicators`, `demand_limitations`. The observed text must occur exactly in the saved text or a JSON string. Kinds are public-question, customer-question, ai-question-dataset, search-keyword, search-paa, related-search, search-result, company-material. Access is accessed/supplied/snippet; actual question kinds require a `question_origin` and full/supplied evidence, not snippet-only access. An AI-question dataset also needs `collection_method` and `dataset_scope`.

Each demand indicator records metric, numeric value or null, unit, geography, period, methodology, basis (search-derived/observed-corpus/unknown), limitations and an exact `evidence_excerpt` for a numeric value. The number must occur in the snapshot excerpt. This is an integrity check, not verification of provider methodology or keyword attribution. `[]` means no available indicators; explain the gap. Zero must be actually returned, never filled for missing information. Observed-corpus counts require actual question provenance and collection-method evidence. Search signals cannot be relabeled observed conversations.

Each selection records `prompt_id`, `wording`, `signal_ids`, `commercial_relevance`, `selection_rationale`, `limitations`. Wording is:

- **directly-observed**: exact wording of an actual question with provenance; not a keyword, generated PAA or an inferred rewrite.
- **constructed-from-evidence**: analyst wording based on registered observed language/topics. Both this and directly-observed map to CSV evidence-derived and cite the relevant Q IDs.
- **inferred**: strategic scenario or branded test not demonstrated as asked. It may have evidence seeds, but retains CSV inferred and an explicit rationale.

See the complete [synthetic example](../../../examples/discovery/workshop/question-research.json) and [its prompts](../../../examples/discovery/workshop/buyer-prompts.csv). Its quantities and questions are fictional tests, never demand evidence. If no independent research can be accessed, deliver a limited/inferred plan with the actual failed attempts and scope caveat; do not call it evidence-backed demand.
