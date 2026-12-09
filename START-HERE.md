# Start here — no fork required

Download the universal participant ZIP and extract it as `scalebob-toolkit`. Create a sibling private folder for your company, outside the toolkit and outside Git. Never place credentials or company evidence in the toolkit. Keep the complete private output packs, not only their briefs.

## Choose your path

### Ordinary ChatGPT or Claude

Open a private conversation in a service approved for your company data. Upload one [instruction bundle](chat/README.md), then the needed private files. Start with Company Context if you have only a website; use existing validated context when available. Copy the corresponding [bootstrap prompt](docs/bootstrap-prompts.md#ordinary-chatgpt-or-claude). Ask the assistant which attachments and tools it can actually use. If it cannot extract a ZIP, supply files individually in stages. If it cannot execute validators or hashes, its output remains **UNSEALED / VALIDATION NOT RUN** until checked locally. Save complete files; do not accept ellipses in evidence or output files. No terminal or fork is required for the chat path, but sealing may require a file-capable operator.

### File-capable coding agent

Python 3.10+ and timezone data are sufficient for core commands. Open the extracted toolkit folder, give the agent access only to your separate private company directory, and use the [coding-agent prompt](docs/bootstrap-prompts.md#file-capable-coding-agent). A clone is optional; a fork is not needed. The same skills work with agents that can read files and run ordinary commands. A connected Treg plugin must be authenticated separately if you later authorize paid collection.

Try the entirely fictional offline example first, using a new destination:

```bash
python3 scripts/validate_context.py examples/sample-company
python3 scripts/discovery_intelligence.py validate --run examples/discovery/worked --require-current-report
python3 scripts/build_execution_example.py --run ../private-execution-demo --mode workshop
python3 scripts/discovery_execution.py validate --run ../private-execution-demo
python3 scripts/build_automation_example.py --output ../private-automation-demo
python3 scripts/discovery_automation.py validate --workspace ../private-automation-demo/workspace
```

Use `python` instead of `python3` where that is your Python 3 command. On systems without IANA timezone data, install the optional `tzdata` package in your environment before using Workflow 3; follow your platform's Python setup guidance. All paths above may contain spaces when quoted. The examples never make provider calls.

### Grok Bot desktop

Use the [deployment guide](docs/grok-bot-deployment.md) and [Grok Bot bootstrap](docs/bootstrap-prompts.md#grok-bot-desktop). Connect the native Treg plugin through **Connect apps**; no terminal installation or provider API-key entry is required for that connector. Keep the company workspace in persistent private storage accessible to the Bot. Verify billing identity and tools before any paid work. Begin with saved evidence and zero new spend. **One automatic scheduled live cycle passed on 10 December 2026.** See the [anonymous test summary](validation/README.md#scheduled-live-orchestration-test). Long-term weekly reliability remains unverified; validate your own deployment rather than treating a configured routine as proof.

## Work through the system

| Starting material | Next step | Review boundary |
| --- | --- | --- |
| Website / supplied company material | Company Context bundle or skill | Review draft, gaps and exact version; founder strategy is not independent technical proof |
| Existing context | [Workflow 1](docs/discovery-quickstart.md) | Qualify evidence-backed buyer questions, review/freeze wording, then obtain any missing collection budget |
| Complete validated discovery run | [Workflow 2](docs/discovery-execution-quickstart.md) | Review substantive assets and exact revisions; no automatic publication or outreach |
| Context + saved discovery + assets | [Workflow 3](docs/discovery-automation-quickstart.md) | Persist real decisions; resume current work without duplicating completed cycles |

[Treg setup](docs/treg-setup.md) covers your billing team, live pricing and explicit ceilings. Manual answer capture/import remains supported. No alternative provider is automatically substituted. Preserve source restrictions and unknown information; absent evidence is not a zero-demand or zero-visibility finding.

Open the saved HTML brief offline or request an [optional PDF export](docs/report-design-system.md). Keep notices with branded reports. Review one or two meaningful priorities rather than treating every candidate as an approved task. Back up complete private packs and decision history under your own access controls.
