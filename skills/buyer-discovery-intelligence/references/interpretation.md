# Interpretation, counts and source evidence

## Read before classifying

Read complete answers, but classify only commercially useful findings. Prioritize target presence, relevant competing vendors and why they are recommended, buying criteria, material brand inaccuracies and actionable source gaps. Keep incidental technologies/publishers/images in raw observations without mandatory findings. Preserve classification distinctions for any entities selected. One focused analysis plus a targeted audit of key claims/counts is preferable to repeated exhaustive passes. Omitted entities are unassessed, not absent.


Analyze complete text and Markdown alongside the structured fields. Record actual wording in `evidence_excerpt` and identify its field. A finding linked to several observations must have that excerpt in **each** linked observation; otherwise split it into separate findings. Do not use an analyst paraphrase as a verbatim excerpt.

Use vendor names and aliases only when the reference can be resolved. Mark ambiguous names `entity_type: ambiguous` and retain uncertainty. Distinguish an answer's named candidates from a provider-extracted entity, a source title, an integration, a publisher, an image label or a follow-up UI choice. A missing entity array never means that no vendors appear.

`mention_scope` separates `answer`, `source-only` and `ui`. `entity_type` separates `vendor`, `integration`, `publisher`, `image` and `ambiguous`. Use `recommendation: yes` only for actual positive advice, `conditional` for advice tied to a stated condition, `no` for a mere mention or exclusion, and `unknown` where the evidence is ambiguous. Preserve the condition in the excerpt/interpretation. Numbering alone is not an explicit comparative rank; leave `explicit_rank` empty unless the answer actually states a rank and the excerpt supports it.

For brand facts, link the relevant Module 00 claim IDs and set `claim_assessment` honestly. `consistent` means consistent with the referenced context, not independently true. `mismatch` or `disputed` retains conflicting assertions. Use `unknown` when support is insufficient and `not-checked` when no claim comparison was performed. Never replace a disputed source observation with founder preference.

## Citation layers

Keep all original records and URLs. `provider_sources` are provider-extracted sources; `citation_pills` retain grouping IDs; `markdown_links` are ordinary answer links; `image_links` are image references; `displayed_citations` records explicitly supplied manual displayed citations. `retrieved_links` remains unavailable unless actually exposed. These layers can overlap but must not be silently merged into a single claim-support count.

The validated ChatGPT capture had more structured source/pill URLs than ordinary Markdown links. Its source flags did not establish which pages supported answer claims. The validated Gemini capture had several fragment URLs on the same page. `citationPillId` and source `position` are neither unique row IDs nor recommendation ranks.

Use observation-scoped row IDs in findings, such as `O001:S001` or `O001:L001`, preserving the original grouping/position in the row. Candidate pages can be deduplicated after removing fragments and known tracking parameters; keep the original URL/anchor alongside the canonical page. Do not discard unknown query parameters that may identify different content.

## Inspect before making source findings

Only an actual inspected page or permitted supplied snapshot can support an inspected-source row. Register snapshots with a stable evidence ID `E001`, URL, publisher, access date and access provenance. Use a short exact evidence passage, with limitations about the source's scope and origin. A selected passage can show a target mention; target absence requires inspection of a sufficiently complete relevant text and an explicit scope limit. Do not infer page-wide absence from a short snippet.

For `blocked` or `uninspected` candidates, keep evidence empty and target presence unknown. A hypothesis may propose investigating the URL, but cannot assert page content, competitor inclusion, target absence, eligibility or a causal role in the engine answer.

Source opportunities should identify a useful next investigation/action with observation/finding/evidence references, commercial rationale and uncertainty. Rank priorities qualitatively (`high`, `medium`, `low`) with a reason. Provide up to three grounded opportunities, fewer when the record is insufficient. Examples of permissible forms are: verify an observed disputed brand fact against primary documentation; investigate a cited comparison page where an inspected passage names an alternative; produce missing public proof for a specific buyer criterion. These are hypotheses for later work, not implemented changes or guarantees of citation.

## Deterministic counts and limits

Count binary brand presence and recommendation per observation, not repeated name occurrences or multiple findings. Keep engine, prompt class and stage boundaries. Eligibility requires a successful unbranded answer; partial/failed/no-answer records and unattempted pairs are separate coverage states, not brand absence. Branded probes stay outside the unbranded denominator. Source-only, integration and UI names do not become vendor presence in answer counts. Report no-citation observations explicitly. Keep target-owned ordinary/displayed links distinct from target-owned candidate source records; neither alone verifies factual support, and provider-source presence is not a displayed owned-citation claim.

Keep repeat IDs and sample conditions visible. A later draw is another observation, not independent proof of a trend; compare compatible surfaces/settings and label known differences/unknowns. A tiny sample does not measure universal visibility, ranking, demand or conversions. Independent single-turn observations do not show literal buyer-journey drop-off. No generalized score, invented volume or causal attribution.

Before delivery, manually audit each recommendation, rank, key brand claim and opportunity against the underlying record; audit the counts independently on a small sample. Automated checks detect broken references, unsupported excerpts and structural contradictions, but cannot certify truthful source interpretation, permissions, identity or representativeness.
