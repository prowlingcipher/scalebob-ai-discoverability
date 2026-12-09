# Treg setup, billing identity and spending

Each participant uses **their own Treg account, billing team and credits**. The toolkit contains no keys, shared account, included credit balance or payment configuration. An AI assistant subscription is separate from provider charges. Reading this guide grants no spending authority.

## Connect your account

Sign in to [Treg](https://treg.to) with your own account and identify the billing team you intend to use. Use your assistant's supported Treg connector and its authentication flow. Availability varies by assistant/account; a text bundle does not install a connector. If unavailable, use the manual import path below rather than assuming Python or an arbitrary provider can call Treg.

**Grok Bot desktop native path (owner-tested; interface may change):**

1. Open **Connect apps**.
2. Search for **Treg**.
3. Select the Treg plugin published by **Superdesign**, containing one connector and one skill.
4. Click **Connect** and complete authentication with your own Treg account and intended billing team.
5. Ask the Bot to verify connectivity, billing team, balance and endpoint pricing through free metadata operations only.

The tested native path required no terminal installation, API-key entry or manual MCP configuration. Do not install unrelated similarly named packages. [Grok Bot app-connectivity reference](https://docs.grok.com/grok-bot/computer-and-apps).

**Fallback: custom remote MCP connector.** If the native connector is unavailable, use the assistant's supported custom remote MCP interface with `https://treg.to/mcp/` and OAuth authentication. Authenticate your own Treg account/team; do not paste a provider API key into a prompt or toolkit file. This fallback endpoint is supplied by the owner; its setup was not independently executed in release validation. Recheck the current [Treg documentation](https://treg.to/llms.txt) and host connector support. Do not configure both paths as an implicit failover or duplicate collection mechanism.

## Verify the billing team before spending

Ask the assistant:

```text
Use Treg metadata only. Show the authenticated identity and billing team/name
reported by balance, available balance and in-flight holds. Confirm that the team
matches my intended [TEAM]. Read catalog_get for the exact proposed endpoints and
report parameters, units, optional surcharges and maximum plan cost. Do not call
any paid endpoint, purchase credits, retry or switch providers.
```

Treg's `balance` metadata may expose `identity`, `team`, `team_name`, `teams`, `balance_usd` and `holds_micro`; not every field is guaranteed. Match the returned identity/team with your Treg account's billing view. If team identity is absent or ambiguous, verify it in your account before proceeding; a positive balance alone is insufficient. If wrong, select/reconnect the correct account/team through the supported UI and repeat the metadata check. Do not invent a `team` parameter on paid calls or assume another assistant session shares the same billing team. Keep account IDs and screenshots private.

## Authorize a concrete plan

The agent prepares and freezes exact prompts/settings first, then presents:

- Purpose, company scope, question research and answer counts, fixed endpoints, language and requested geography.
- Current prices and charging units, explicit result/page caps, optional fields and worst-case total including research. Serpstat related keywords are priced per returned keyword: cap rows explicitly.
- Your intended billing team, available balance/holds, per-run or per-cycle ceiling, period ceiling and expiry where recurring work is contemplated.
- Separate model/subscription costs, failure policy and the actual approved wording/record. No automatic retry, provider substitution or credit purchase.

Use `catalog_get` immediately before execution for the exact endpoint parameters/prices. Do not rely on old prices in examples or assume a catalogue template authorizes extra fields. Supported answer normalization is for `cloro.ai-search.chatgpt.scrape` and `cloro.ai-search.gemini.scrape`. Approved question-research choices may include `serpstat.google.keywords.ideas`, `serpstat.google.keywords.volume` and `cloro.google.serp.organic`, with explicit returned-row/page limits. None is invoked by a core Python helper.

Record your real approval privately, for example: “I authorize this exact reviewed plan on my verified team [TEAM] up to [USD TOTAL] from existing credits, valid until [TIME WITH OFFSET]. No purchases, automatic retries or substitution. Stop if scope, price, charge or billing identity is uncertain.” This is an example, not approval. A past run's budget is not a new budget. Workflow 3 standing authority must be recorded through its existing policy fields and versioning process; account verification receipts belong in private price/balance evidence, not the public policy template.

Keep complete Treg responses, requests, citations, actual costs, timing, returned IDs and limitations in the private capture envelope. On timeout or unknown charge, stop dependent paid work and reconcile the existing call. Treg can expose `call_result` for recovery; retrieval is not permission to issue a new call. Do not use a new idempotency key to retry an uncertain request. The toolkit does not automatically retry, reroute, purchase or bill; the connected agent enforces the approved plan.

After the run, reconcile returned costs, holds and balance changes, identifying any concurrent unrelated spending rather than misattributing it. If balance is insufficient, stop; purchasing credits is the participant's separate decision outside this workflow.

## Manual answer-import fallback

If Treg is unavailable, capture authorized answers yourself using the exact frozen questions and declared engines. Save complete text/Markdown, displayed citations, actual dates/surface and verified settings using [manual-capture.json](../skills/buyer-discovery-intelligence/assets/manual-capture.json). Mark missing/partial/failed captures honestly. Do not synthesize missing answers or add citations that were not displayed. Preserve actual consumer/API provenance; these surfaces are not interchangeable.

```bash
python3 scripts/discovery_intelligence.py import --run /private/company/workflow-1 --capture /private/inbox/P001-chatgpt.json --observation-id O001 --prompt-id P001
python3 scripts/discovery_intelligence.py validate --run /private/company/workflow-1 --require-current-report
```

The existing plan/run must already exist; import each actual observation once. See [collection protocol](../skills/buyer-discovery-intelligence/references/collection.md) for full envelope and review steps. Manual import is a file boundary, **not an integrated alternative-provider API**. The optional DataForSEO AI keyword estimates are not observed ChatGPT conversations and are not a mandatory dependency.

## Documentation basis and limits

Native Grok Bot steps, successful interactive connectivity and one completed scheduled live test were confirmed by the toolkit owner as of 10 December 2026; no application version was recorded. See the [anonymous scheduled-test summary](grok-bot-deployment.md#completed-scheduled-live-test) for results and limits. Current Treg tool metadata confirms balance/catalog/call roles. Official documentation URLs are provided, but this packaging environment could not retrieve Treg/Grok documentation pages because of access restrictions. No account, OAuth fallback, paid endpoint or scheduled collection was exercised by release preparation. Confirm the current UI and your own identity at setup time.
