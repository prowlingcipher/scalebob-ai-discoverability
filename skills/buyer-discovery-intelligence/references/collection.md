# Collection and import protocol

## Fixed Treg paths and cost control

The authenticated agent connector, not the Python scripts, performs paid collection. Use:

- `cloro.ai-search.chatgpt.scrape`
- `cloro.ai-search.gemini.scrape`

Before new calls, inspect each endpoint's current catalog, available account balance and parameters. Check the existing user authorization for exact prompts, engines, settings and total ceiling. If it does not cover the proposed work, present the concrete plan and expected charge before requesting the missing authorization. Authorization for implementation, a prior smoke test or a different run is not a new pilot budget. Never buy credits, install uninspected scripts, expose keys, substitute providers or automatically retry.

Compute the proposed maximum from current per-endpoint prices and explicit quantity/page/result limits, including research and optional fields. Verify the participant's own billing team and available balance as described in [Treg setup](../../../docs/treg-setup.md). Recheck pricing/credits immediately before the run and stop at the owner's approved cap. Account for actual per-call charges; if a result or charge is missing, stop dependent paid work and reconcile the existing call without re-executing it.

Use the reviewed exact prompt and requested ISO country. Example settings (check the current endpoint schema and price before use):

```json
{
  "prompt": "EXACT REVIEWED PROMPT",
  "country": "US",
  "disableWebSearch": false,
  "include": { "markdown": true, "html": true }
}
```

This is the ChatGPT body. Omit `disableWebSearch` for Gemini unless its current schema exposes a documented equivalent. Do not infer search execution merely because sources are returned. Omit state targeting and premium includes unless explicitly authorized after checking price. Check current charges for Markdown/HTML before selecting them. `include.rawResponse` is a provider-specific optional field; saving the complete Treg response does not require enabling that surcharge.

Keep one standalone tool invocation per approved prompt/engine pair. No target profile, hidden competitor list, prior branded discussion or promotional instruction is supplied to unbranded answering requests. Use a fresh unique idempotency key for a genuinely new draw where supported; keep it in private capture metadata. A new key does not authorize a retry. Provider-internal session reuse/retries may be unknown.

## Save complete captures

For the supported import file boundary, save UTF-8 JSON with this outer structure:

```json
{
  "request": {
    "endpoint_id": "cloro.ai-search.chatgpt.scrape",
    "params": {
      "prompt": "EXACT REVIEWED PROMPT",
      "country": "US",
      "disableWebSearch": false,
      "include": { "markdown": true, "html": true }
    }
  },
  "started_at": "ACTUAL ISO-8601 CLIENT START WITH OFFSET",
  "finished_at": "ACTUAL ISO-8601 CLIENT FINISH WITH OFFSET",
  "elapsed_ms": null,
  "response": {},
  "error": null
}
```

Replace `response` with the **complete tool result object**, not a selected projection, excerpt, screenshot transcription or catalog example. Copy actual timestamps and elapsed measurement where available; leave unavailable optional values null. Keep thrown transport errors in `error` and preserve whatever response arrived. Do not fabricate a successful response. The original saved bytes are archived and hashed on import. The capture can contain gateway call IDs and hosted artifact URLs; it belongs outside Git.

The normalizer preserves provider sources, citation-pill groups, ordinary Markdown links, images, entity candidates, full text/Markdown, follow-up form and hosted HTML URL separately. A hosted URL is only a reference: do not claim it was visited, retained permanently or matched the consumer UI. Never automatically submit forms or treat selected defaults as buyer answers.

## Manual capture with no Treg account

Copy [manual-capture.json](../assets/manual-capture.json) into the private inbox. Fill the exact frozen prompt, observed engine and surface, actual capture time and complete answer. Use the engine identifier from the frozen plan (normally `chatgpt` or `gemini`); describe its particular consumer/API interface in `surface`. A different engine needs a new plan with that engine declared. Keep unknown fields null and explain limitations. Use a consumer web surface or an official model API only when permitted; label which one was used. Different surfaces are not interchangeable observations.

For independent unbranded captures, the operator should open a separate session, use temporary/unpersonalized mode where available, disable personalization/plugins where supported, enable search where configurable, and submit only the exact question. Record what was actually verified. Do not claim that an unknown provider session or a manually imported answer was isolated merely because the template says so.

Copy displayed citations with their labels/URLs and the complete Markdown when available. A manually visible citation is still not verified source support. When no citations are shown, preserve an empty array; do not search for convenient replacement citations. Mark incomplete text `partial`, a failed request `failed`, and a completed attempt with no answer `no-answer`. Do not label a fabricated placeholder as a successful answer.

The same `import` command normalizes manual and saved Treg files. Retain manual provenance, including who/what supplied the record, surface, timing limitations and session conditions. Metadata imported from a human is attributed, not independently verified by the script.

## Access and privacy limits

Respect provider/engine terms, consent and access controls. Do not bypass sign-in, paywalls, robots restrictions or restricted profiles. Successful offline processing does not grant rights to republish live answers or guarantee upstream model/session/location fidelity. Keep account IDs, call IDs, private URLs, profiles, raw answers and source snapshots private. No shared credentials, public dataset publication or attendee-pack distribution is authorized by a collection run.

## Research-inclusive budgets and concurrent collection

The two answer endpoints above remain fixed. Question research uses separately approved fixed endpoints and explicit row/page caps described in [question research](question-research.md). Reserve research plus answer cost under one run cap. Safe bounded concurrency, serialized imports, unknown plan-limit handling and phase timing are described in [execution modes](execution-modes.md). No concurrency setting or catalogue template authorizes retries or routed substitution.
