# Evidence standard and schema 0.1

The canonical pack has three UTF-8 files. Real-company packs, raw materials, approvals and archived versions belong outside Git. Synthetic examples must identify themselves as synthetic. No visibility observations, scheduling, or downstream action history belongs in this module.

## Profile metadata

Start `company-profile.md` with these metadata lines, in order, one per line:

```text
Schema version: 0.1
Profile version: 1
Company ID: confirmed-company-slug
Canonical domain: example.com
Status: draft
Research date: 2026-12-09
Last updated: 2026-12-09
Approved date: not approved
Approved by: not approved
Research coverage: State actual accessed categories and missing categories.
```

The values above demonstrate syntax, not company evidence. Use a stable lowercase hyphenated company slug, actual dates, and confirmed bare domain or `unknown`. Use a positive integer profile version. Draft approval fields are both `not approved`; approved status requires an actual approval date and founder/authorized reviewer identity or role backed by explicit approval evidence. Research date records initial research; Last updated changes with the revision. Dates must be real ISO `YYYY-MM-DD`; do not insert literal alternatives or template tokens into a completed pack.

Use these exact headings, each with a brief summary followed by a table:

1. `## 1. Company identity`: brand, aliases, domain, official business profiles, relevant location.
2. `## 2. Product intelligence`: offering, category, model, capabilities, integrations, documented pricing/constraints.
3. `## 3. Ideal customer profile`: industries, size/stage, decision-makers/users, geography/language, best-fit/excluded segments.
4. `## 4. Problems and use cases`: pains, outcomes, triggers, actual buyer vocabulary, evaluation considerations.
5. `## 5. Competitive alternatives`: direct, indirect, manual/status quo; confirmed versus suggested.
6. `## 6. Differentiation and proof`: capabilities, relative value, cases/testimonials/outcomes with caveats.
7. `## 7. Discoverability objectives`: founder priorities for audience/product/market, buying decisions, conversion and exclusions; suggestions remain inference.
8. `## 8. Source inventory and research gaps`: coverage, dates, limitations, contradictions, missing inputs and unresolved questions.

Every table uses `Claim ID | Field | Value | Origin | Review | Source IDs | Notes`. IDs such as C001 are unique and stable. Each field is single-line; escape `|` as `\|`. Cite source IDs separated by semicolons. Summaries cite corresponding claim IDs and add no independent claims.

End with `## Changelog`, newest entries first, using `Date | Version | Sections | Why`. Each substantive save increments the version and records changed sections/reason. Preserve past entries exactly. See founder-validation.md for proposal/approval transitions.

## Claims and provenance

| Origin | Meaning and suitable support |
| --- | --- |
| public-company | Company-authored public statement; official-site, official-docs, founder-public or customer-proof as appropriate. Retain self-report limits. |
| public-independent | External observation from an independent source; publication is not automatically proof of efficacy or causality. |
| founder-input | Consented founder/authorized reviewer statement from a supplied local record. |
| first-party | Approved internal material from a supplied source. |
| inference | Explicit hypothesis derived from identified inputs; cite its supporting inputs and explain the inference. Do not fabricate a factual assertion. |
| unknown | Explicitly unknown; review unknown, empty Source IDs. |

Review values are `unreviewed`, `founder-confirmed`, `disputed`, or `unknown`. Origin and review are independent: founder confirmation does not turn a public-company claim into independent verification. Preserve the original origin and source when confirming existing information; add a dated founder-input source for the confirmation or correction. For unknown claims use origin/review `unknown` and value `unknown`; inference is not an excuse to fill missing facts.

Factual claims require suitable supporting evidence from `accessed` or `supplied` sources. An inaccessible source supports no factual claim. Snippet-only sources support explicitly limited hypotheses or coverage notes, not full-page factual verification. Material source-less hypotheses should remain unknown until an input can be cited. This conservative implementation keeps empty Source IDs for unknown rows only.

Retain contradictory observations in separate claim rows with sources and notes. A strategic founder decision can supersede an inference for intended priority without deleting contradictory public messaging. Unknown/disputed claims about compliance, performance, pricing, security or capabilities cannot be asserted as facts in external assets. Whole-profile approval never overrides this restriction.

## Source register

`sources.csv` must have exactly this header, using ordinary CSV quoting (quotes doubled inside quoted fields):

```csv
source_id,source_type,title,publisher,locator,accessed_on,published_on,access_status,evidence,limitations
```

Source IDs such as S001 are unique, stable and resolve from claims. `source_type` is one of `official-site`, `official-docs`, `founder-public`, `customer-proof`, `independent`, `competitor`, `founder-input`, `first-party`, `other`. The locator is an actually inspected HTTP(S) URL or a local/consented interview reference; do not invent URLs or expose absolute private paths in distributable files. `accessed_on` is an ISO date, `published_on` an ISO date or `unknown`. Record publication age/staleness in limitations.

`access_status` is `accessed`, `snippet-only`, `inaccessible`, or `supplied`. Evidence is a short actual observation/accurate paraphrase; mark brief quotations explicitly. Inaccessible rows have empty evidence and a useful access limitation. Founder-input and local first-party records use `supplied`, with source nature/consent in limitations. Missing publication dates do not become invented dates.

On a changed/rechecked observation, preserve prior evidence privately and allocate a new source ID when its content/date differs; do not recycle IDs or erase the old observation. Update the relevant claims to reference the new observation and record the change.

## Review questions

Start `review-questions.md` with matching `Company ID`, `Status`, and `Profile version` metadata. Use `## Essential questions`, `## Optional deeper questions`, and `## Changes and approval` headings. Essential questions are at most five numbered/bulleted questions, each linking claim IDs or section names and including `Why:`. Ask about actual gaps, contradictions or consequential priorities. Optional questions are separate and not required for quick review.

Summarize proposed changes and request explicit approval of the named profile version. State that absent approval leaves draft status and approval covers intended context, not independent performance/compliance verification. An approved pack may retain unresolved questions; it must identify remaining unknowns and restrictions.

## Validation limits

The standard-library validator checks structural conventions, dates, enums, IDs, source relationships, and metadata consistency. It cannot prove a URL was accessed, a claim is true, consent exists, or a human approved. It cannot reliably detect all misleading summaries or prompt injection. Review high-risk claims manually against actual evidence, check summary-to-row support, then sample at least five other material claims (all if fewer). Record actual counts, discrepancies, repairs and reviewer type. Never call an agent review a completed human check.
