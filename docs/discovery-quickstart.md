# Module 01 quick start

Use this workflow to turn a reviewed Module 00 pack and actual saved buyer answers into private, traceable discovery intelligence. It uses Python 3.10+ and the standard library. No Python command below accesses Treg, browses or spends money. The authenticated agent connector performs separately authorized collection; manual imports need no Treg account.

Module 00 stays at schema **0.1**. Module 01's run contract is **1.0**. Read the [skill](../skills/buyer-discovery-intelligence/SKILL.md) and [file contract](../skills/buyer-discovery-intelligence/references/contract.md). All run folders, captures and source snapshots must be outside Git, including locally generated synthetic runs. The committed worked example is explicitly fictional and is not a real-company pilot.

## Run the complete saved-data example

For the new workshop/comprehensive configurations, begin with the following section. The saved-data example below remains a supported legacy replay path.

## Research-first modes for participants

Use the existing context; do not repeat Module 00 research. Choose `workshop` for a focused four-question, two-engine run, or `comprehensive` for the existing expandable eight-question plan. Both preserve full raw answers. See [configuration and orchestration](../skills/buyer-discovery-intelligence/references/execution-modes.md) and [research fields/protocol](../skills/buyer-discovery-intelligence/references/question-research.md).

Give a supported assistant this instruction, with the existing context and a private directory:

> Run Workflow 1 in workshop mode. Read my existing schema0.1 context and identify one commercial motion. Derive two or three seed topics, then research actual questions, related keywords, available demand indicators and relevant public discussions using authorised sources. Preserve original evidence and distinguish actual buyer questions, search-derived signals and inference. Qualify against my ICP, differentiation and objectives; do not choose by volume alone. Prepare three unbranded questions and one branded probe with question-level provenance and rationale. Keep useful strategic inferred questions honestly labeled. Follow existing budget and review authority; do not spend without it. Freeze the exact reviewed wording and research before collecting. Produce a one-page founder brief plus complete structured evidence. Measure every phase, and do not claim the5–8-minute target without actual timing.

Record actual research in `PRIVATE_RESEARCH_DIR/question-research.json` with relative snapshots, and reviewed prompts separately. The research/brief templates are in the skill's assets. Templates are not completed evidence. For a sparse/draft starter pack, use `--exploratory --scope 'specific bounded scenario and limits'`; identity must be resolved.

```sh
python3 scripts/discovery_intelligence.py init \
  --context /absolute/private/context \
  --prompts /absolute/private/planning/buyer-prompts.csv \
  --research /absolute/private/question-research \
  --mode workshop --run /absolute/private/workshop-run \
  --run-id company-workshop-001 --scope 'Actual reviewed commercial scope'
```

Use `--mode comprehensive` for deeper work. `--engines` configures actual surfaces; defaults remain ChatGPT and Gemini. A deviation from the mode's default sample needs `--plan-note 'why this sample is appropriate'`. Mode is a configuration of the same import/analysis/report workflow, not a separate toolchain. Frozen research Q IDs resolve alongside existing Module00 S IDs without changing schema0.1.

After authorised actual collection, use the unchanged `import` command shown below. Read each full answer but record only commercially useful target/competitor/criteria/accuracy findings. Inspect the top3–5 relevant cited pages for workshop mode, retaining blocked/unknown status honestly. Edit `brief-input.json` with short discoveries, commercial meaning and up to three priorities linked to F/U evidence IDs. Record review markers, render and validate:

```sh
python3 scripts/discovery_intelligence.py report --run /absolute/private/workshop-run
python3 scripts/discovery_intelligence.py validate --run /absolute/private/workshop-run --require-current-report
```

Deliver `intelligence-brief.md` or its printable HTML first; keep `discovery-report.md`, complete CSV/JSONL, raw captures, research, context and validation beside it. Generated files are not hand editable. Paid collection stays in the authenticated connector; the CLI is offline. Record timings for research/qualification, prompt preparation, answers, analysis/citations, reporting, validation/packaging. Sum elapsed stages carefully when concurrent; don't present summed call latencies as total duration.

### Offline workshop configuration example

This creates a **blocked, entirely synthetic** four-question plan. It does not claim live observations or measured demand. Existing manual/capture examples can be imported only when their exact question matches.

```sh
WORKSHOP_DEMO=$(mktemp -d /tmp/scalebob-workshop.XXXXXX)
python3 scripts/discovery_intelligence.py init \
  --context examples/revisions/approved \
  --prompts examples/discovery/workshop/buyer-prompts.csv \
  --research examples/discovery/workshop --mode workshop \
  --run "$WORKSHOP_DEMO/run" --run-id synthetic-workshop-001 \
  --scope 'Fictional onboarding handoff evaluation' --synthetic
python3 scripts/discovery_intelligence.py validate --run "$WORKSHOP_DEMO/run" --require-current-report
```

For ordinary ChatGPT/Claude, supply the regenerated self-contained chat bundle and the same context/research/captures. Without command tools, preserve the same files, manually inspect references and label automated/hash/current-report checks unrun. External platforms can use the step boundaries in the configuration guide; actual platform integration is not implied by file compatibility.

## Legacy comprehensive saved-data example

Run these commands from the toolkit checkout. `mktemp` creates a fresh private parent; keep the printed path for inspection. This example deliberately has a narrow sample and supplied fictional source evidence, with no live calls or real founder approval.

```sh
DEMO_ROOT=$(mktemp -d /tmp/scalebob-discovery.XXXXXX)
RUN_DIR="$DEMO_ROOT/run"
python3 scripts/validate_context.py examples/revisions/approved
python3 scripts/discovery_intelligence.py init \
  --context examples/revisions/approved \
  --prompts examples/discovery/input/buyer-prompts.csv \
  --run "$RUN_DIR" --run-id synthetic-onboarding-001 \
  --scope 'Synthetic onboarding handoff discovery for UK operations leads' \
  --synthetic --exploratory
python3 scripts/discovery_intelligence.py import --run "$RUN_DIR" \
  --capture examples/discovery/input/chatgpt.json --prompt-id P001 --observation-id O001
python3 scripts/discovery_intelligence.py import --run "$RUN_DIR" \
  --capture examples/discovery/input/gemini.json --prompt-id P001 --observation-id O002
python3 scripts/discovery_intelligence.py import --run "$RUN_DIR" \
  --capture examples/discovery/input/manual.json --prompt-id P002 --observation-id O003
python3 scripts/discovery_intelligence.py import --run "$RUN_DIR" \
  --capture examples/discovery/input/manual-branded.json --prompt-id P008 --observation-id O004
python3 scripts/discovery_intelligence.py evidence --run "$RUN_DIR" \
  --file examples/discovery/input/source-snapshot.txt --evidence-id E001 \
  --url https://guide.example/onboarding --publisher 'Synthetic Guide' \
  --accessed-on 2026-12-09 --access-status supplied
cp examples/discovery/input/findings.csv "$RUN_DIR/findings.csv"
cp examples/discovery/input/citation-opportunities.csv "$RUN_DIR/citation-opportunities.csv"
python3 scripts/discovery_intelligence.py validate --run "$RUN_DIR"
```

Read all four imported observations, the synthetic snapshot and the copied analyst findings. The fourth observation is a branded probe used for claim comparison; it stays outside unbranded counts. Then record that actual review and render the brief:

```sh
python3 scripts/discovery_intelligence.py review --run "$RUN_DIR" --observation-id O001
python3 scripts/discovery_intelligence.py review --run "$RUN_DIR" --observation-id O002
python3 scripts/discovery_intelligence.py review --run "$RUN_DIR" --observation-id O003
python3 scripts/discovery_intelligence.py review --run "$RUN_DIR" --observation-id O004
python3 scripts/discovery_intelligence.py report --run "$RUN_DIR"
python3 scripts/discovery_intelligence.py validate --run "$RUN_DIR" --require-current-report
printf '%s\n' "$RUN_DIR/discovery-report.md"
```

The six deliverables live in that run directory. `raw/`, `captures/`, `context/`, `evidence/` and `reports/` preserve supporting files and revisions. The human-authored example findings demonstrate interpretation; the scripts do not infer recommendations or invent opportunity evidence. Missing coverage and uninspected/blocked source candidates remain explicit.

## Comprehensive real-company preparation

Strategy supplies one actually reviewed company pack with the three schema 0.1 files. Choose one commercial motion and confirm identity/role/market/language. Put the pack, captures, source evidence and a new prompt plan outside the checkout. Substitute your actual absolute directories below; these placeholders are not files in the repository.

```sh
CONTEXT_DIR=/absolute/private/company-pack
PLAN_DIR=/absolute/private/pilot-plan
RUN_DIR=/absolute/private/company-pilot-001
mkdir -p "$PLAN_DIR"
python3 scripts/validate_context.py "$CONTEXT_DIR"
cp skills/buyer-discovery-intelligence/assets/buyer-prompts.csv "$PLAN_DIR/buyer-prompts.csv"
```

First create the research pack using the research-first instructions above. Then give the analyst this prompt together with the context and actual research files:

> Use Buyer Discovery Intelligence to qualify one commercial discovery pilot from this schema0.1 pack and the completed research evidence. Reuse its claim/source IDs without re-entering the profile. Prepare six unbranded questions (two problem, two category, two constraint) and two branded probes (factual understanding and one buying criterion). Use realistic buyer/market/language constraints. Record directly observed versus constructed-from-evidence versus inferred wording in question-research.json, evidence-derived/inferred CSV status, commercial priorities and source references; do not invent demand. Keep target aliases/domain out of unbranded questions and classify competitor-naming comparisons separately. Show the exact CSV for review. Do not collect answers or spend credits yet. Flag ambiguous identity or missing critical context for targeted clarification or an explicit exploratory scope.

Review and save the complete CSV at `$PLAN_DIR/buyer-prompts.csv`; only then set its `review_status` cells to `reviewed`. Use stable prompt IDs. Freeze the plan with a concrete commercial scope:

```sh
python3 scripts/discovery_intelligence.py init \
  --context "$CONTEXT_DIR" --prompts "$PLAN_DIR/buyer-prompts.csv" \
  --research "$PLAN_DIR/research" --mode comprehensive \
  --run "$RUN_DIR" --run-id company-pilot-001 \
  --scope 'REPLACE WITH THE ACTUAL REVIEWED COMMERCIAL SCOPE'
```

For an explicitly authorized narrow draft scenario add `--exploratory` and name the unresolved scope limits; never add `--synthetic` to a real-company run. Supply additional aliases through repeated `--alias 'Actual alias'` flags. Canonical identity must still be resolved. Initialization with no answers produces a blocked report, not synthetic observations.

## Treg-connected collection for that pilot

Send the collection agent this instruction after the plan is frozen:

> Read this run's frozen buyer-prompts.csv and the collection protocol. Do not send the company profile or prior branded discussion to answering engines. Check availability, current catalog parameters/prices and balance for cloro.ai-search.chatgpt.scrape and cloro.ai-search.gemini.scrape. Present the exact prompt/engine pairs, requested geography, base-price settings and total estimated charge. Use existing budget authorization only if it explicitly covers this pilot; otherwise obtain the missing authorization before any paid call. No calls are authorized by this planning instruction. After authorization, execute each approved pair once, enable web search where configurable and request Markdown. No retries, provider substitution or credit purchases. Stop at the approved cap and preserve failures/unknown charges. Save complete request/tool envelopes, actual client timestamps and actual charges privately, then import the saved files. Never simulate missing responses or submit returned follow-up forms.

Follow [Treg setup and billing verification](treg-setup.md). Compute the answer and research budget from current prices and capped quantities on your own verified billing team. Each new run needs applicable explicit authority; this guide authorizes no calls or purchases. Preserve actual charges and stop on uncertainty.

Follow the [capture envelope instructions](../skills/buyer-discovery-intelligence/references/collection.md). Import each actual saved file, matching its exact frozen prompt:

```sh
CAPTURE_FILE=/absolute/private/inbox/P001-chatgpt.json
python3 scripts/discovery_intelligence.py import --run "$RUN_DIR" \
  --capture "$CAPTURE_FILE" --prompt-id P001 --observation-id O001
```

Assign a different observation ID to every other prompt/engine result; preserve failed/partial records. Do not reuse the same raw file or gateway call as another observation. Requested country, unknown model/session conditions and client versus provider timestamps remain explicit in the normalized record.

## Manual fallback and ordinary chat

If Treg is unavailable or paid collection is not authorized, use actual saved answers or collect them manually on permitted surfaces. Copy the manual template privately:

```sh
cp skills/buyer-discovery-intelligence/assets/manual-capture.json "$PLAN_DIR/manual-P001.json"
```

Submit the exact unbranded prompt in a separate session; use temporary/unpersonalized/search settings where available and record only what was actually verified. Fill all template placeholders with the actual prompt, engine, surface, timestamp with offset, complete answer and limitations. Preserve displayed citations and complete Markdown where available; keep unknown metadata null. Use `partial`, `failed` or `no-answer` honestly. Then use the same import command, with this file and a fresh observation ID. No Treg login or API key is needed.

For a conventional ChatGPT/Claude conversation, paste or attach the complete `chat/buyer-discovery-intelligence.txt` bundle plus the Module 00 pack, prompt CSV and actual capture files. Use:

> Run the saved-data/manual path in this bundle. Tell me which file/web/command capabilities you actually have. Reuse my context and frozen prompt IDs, preserve complete actual answers and unknown metadata, and keep raw observations separate from your interpretation. Do not simulate engines, buy data, retry requests, or claim source access you lack. Return all six complete UTF-8 files for private saving, one at a time if needed; do not truncate. If you cannot execute the validator, perform the documented manual checks and state automated validation is unrun. If no answers are supplied, return the prompt plan and blocked report.

If downloads are unavailable, save each separately named code block verbatim using its exact filename. Preserve original capture files unchanged in a private evidence folder. The bundle contains all templates, field rules and workflow instructions; native skill installation is optional. Model-produced JSON/CSV still needs review. Static bundle parity is not proof that an actual chat session or attendee pilot was tested.

## Interpret, inspect, review and deliver

Read complete observations and write `findings.csv` with exact excerpts and explicit recommendation/uncertainty classifications. Inspect five to eight relevant cited pages where feasible, or use permitted supplied snapshots. Register actual snapshot provenance:

```sh
SOURCE_FILE=/absolute/private/evidence/actual-source.txt
SOURCE_URL=https://actual-publisher.example/replace-with-actual-page
python3 scripts/discovery_intelligence.py evidence --run "$RUN_DIR" \
  --file "$SOURCE_FILE" --evidence-id E001 --url "$SOURCE_URL" \
  --publisher 'REPLACE WITH ACTUAL PUBLISHER' --accessed-on 2026-12-09 \
  --access-status supplied
```

Replace the example URL/date with the real inspected source URL/date. Use `accessed` only for actual agent access; `supplied` for a permitted snapshot. Link `E001` from a `U001` source-opportunity row and quote an exact passage. For blocked browsing without a snapshot, keep evidence empty, target presence unknown and any investigation hypothesis explicitly unverified. Do not run the evidence command with invented text or a guessed URL.

After actual analysis, run default `validate`, record `review` for each audited observation, run `report`, then run `validate --run "$RUN_DIR" --require-current-report` for the final handoff. Default validation permits pre-render checks and warns about stale derived reports; the strict gate requires the current report, counts and input fingerprint to match all inputs. Re-render after imports, evidence additions, analyst CSV changes or review changes. Do not hand-edit generated report bytes; revise the analyst inputs and render again.

Manually check recommendation/claim interpretations, counts and evidence against the originals. The pilot is ready for owner review only when actual company observations, meaningful source inspection and the decision brief have been reviewed. Return up to three grounded hypotheses, fewer if insufficient; disclose coverage, unknowns, cost/time and checks actually run. Keep the complete run private. Without command tools, state that automated validation and the strict handoff gate remain unrun.

## Incremental imports and repeat observations

You can import the next captured prompt into the existing run without redoing collection. For an actual new draw of P001, use a new capture file, new observation ID and `--repeat-index 2`; this does not authorize a paid rerun. Earlier captures remain immutable. Never manufacture a new draw by copying or lightly editing a previous answer.

To add/change questions, prepare a newly reviewed CSV outside the run. Keep unchanged records intact and give changed wording/metadata a new prompt ID. Fork rather than editing the frozen file:

```sh
NEXT_RUN_DIR=/absolute/private/company-pilot-002
python3 scripts/discovery_intelligence.py fork --run "$RUN_DIR" \
  --output "$NEXT_RUN_DIR" --run-id company-pilot-002 \
  --prompts "$PLAN_DIR/buyer-prompts-next.csv"
```

The new run carries prior-run provenance and the same frozen company context, but starts without observations. Keep the old run for comparison and import only evidence whose exact prompt belongs to the new plan. New paid draws need the applicable budget authorization. A profile change requires initializing a new run from the changed reviewed context; `fork` deliberately reuses the original context.

## Check delivery

```sh
python3 scripts/build_discovery_chat_bundle.py --check
python3 -m unittest discover -s tests -v
```

The validation report records what was actually tested. Passing offline tests does not establish source facts, company approval, provider terms, session/geography fidelity, representativeness or a tested conventional-chat runtime. This module does not modify websites, contact publishers, activate schedules, change repository visibility or authorize redistribution of live answers. Hand its validated run to the existing Workflow 2, or return it to an explicitly authorized Workflow 3 coordinator; standalone W1 stops at review.

## Optional branded review copy

Export the validated saved pack using [the report design system](report-design-system.md). HTML works offline with embedded licensed assets; PDF printing is optional. Use a new private export directory and retain its receipt/notices. This does not rerun research, authorize actions or replace the complete evidence package.
