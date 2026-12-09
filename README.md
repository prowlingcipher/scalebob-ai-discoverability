# ScaleBob AI Discoverability Kit

A portable, founder-supervised system for understanding how buyers discover your company, preparing evidence-backed improvements, and coordinating repeatable work. **No GitHub fork is required.** Download and extract the participant ZIP; keep company files in a separate private folder.

**Release candidate 0.1.0-rc.2.** Publication approval is pending. This package does not activate schedules, provide provider credits or authorize external action.

| What you use | What to open |
| --- | --- |
| Ordinary ChatGPT or Claude | [Start here](START-HERE.md), then upload the appropriate [instruction bundle](chat/README.md) and private company files |
| A file-capable coding agent | Open the extracted toolkit folder; give it the [exact bootstrap prompt](docs/bootstrap-prompts.md#file-capable-coding-agent) |
| Grok Bot desktop | Follow [Grok Bot setup](docs/grok-bot-deployment.md), connect your own Treg account and start with a zero-spend historical replay |

## Four connected capabilities

1. **Company Context Engine:** research and review a company profile, evidence sources and unresolved questions. Schema 0.1 distinguishes observed facts, founder strategy, assumptions and disputed claims.
2. **Workflow 1 — Discovery Intelligence:** research buyer questions; capture or manually import answers; identify commercially useful recommendations, positioning and source opportunities. Workshop defaults to four questions across ChatGPT and Gemini; comprehensive defaults to eight, expandable.
3. **Workflow 2 — Discovery Execution:** turn saved evidence into substantive documentation changes, proof/test kits and qualified content or external opportunities. Prepared assets await exact-version founder decisions.
4. **Workflow 3 — Discoverability Automation:** coordinate the existing stages, retain knowledge and action/decision history, compare compatible observations, prevent duplicate work and resume controlled interruptions. A complete briefing is not evidence that every action is implemented.

Workshop discovery reports should be prepared in advance, with initiation demonstrated live. A 5–8-minute completion target is **not guaranteed**. Comprehensive mode uses the same contracts and machinery with broader evidence and analysis.

## Run the offline example

Python 3.10+ with timezone data is sufficient. No Git, package installation, account, key or paid call is needed for the core example. From the extracted toolkit folder, choose a new output directory outside it:

```bash
python3 scripts/build_automation_example.py --output ../private-demo
python3 scripts/discovery_automation.py validate --workspace ../private-demo/workspace
```

The example contains fictional companies and synthetic approvals only. Open the saved recurring brief and inspect its ledger. See [participant quick-start](START-HERE.md) for context, intelligence and execution steps; [validation](validation/README.md) distinguishes actual checks from untested deployment capabilities.

## Accounts, evidence and reports

Use [your own Treg account and verified billing team](docs/treg-setup.md); authorize a bounded budget before paid work. The integrated answer capture paths are Cloro ChatGPT and Gemini through Treg. The [manual import fallback](skills/buyer-discovery-intelligence/references/collection.md#manual-capture-with-no-treg-account) is available; it is not an arbitrary-provider integration. Neither an AI subscription nor this ZIP includes Treg credits.

Keep full answers and evidence privately. A citation is not proof; a mention is not a recommendation; search-derived estimates are not observed AI conversation volume. Approval, implementation and verified outcomes stay separate. One automatic Grok Bot scheduled live cycle passed on 10 December 2026; see the [anonymous validation summary](validation/README.md#scheduled-live-orchestration-test). This does not establish long-term weekly reliability or unrestricted external execution.

[Branded HTML reports](docs/report-design-system.md) embed approved fonts and SVG assets for offline use. PDF export is optional. [MIT](LICENSE) covers code/documentation; [limited brand use](BRAND-USE.md) covers ScaleBob identity; fonts retain their [OFL notices](assets/reports/NOTICE.txt). No endorsement or unrestricted trademark licence is granted. [Attribution](ATTRIBUTION.md) preserves upstream terms.

Maintainers: [publishing and main-branch protection](docs/publishing.md). Organizers: [private starter-kit distribution](docs/private-distribution.md). Do not publish company files with the toolkit.
