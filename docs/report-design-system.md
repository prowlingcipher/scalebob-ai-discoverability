# ScaleBob report design system

Design system 1.0 · approved presentation, optional exports.

The same editorial system serves the Company Context founder summary, Workflow 1 intelligence brief, Workflow 2 execution brief and Workflow 3 recurring decision brief. These are derived review surfaces. Evidence, Markdown, CSV, JSON, approval bindings and workflow contracts remain authoritative and unchanged. Branding neither approves a claim nor authorizes an action.

## Approved identity and rights

Source: the owner-approved ScaleBob Plum & Acid report identity and launch wordmarks. The 25 November 2026 launch logo approval supersedes earlier direction-only references. The public [asset inventory](../assets/reports/provenance.json) records exact SHA-256 values; full original source provenance is retained in private audit records. The supplied fonts, wordmarks and licence notices remain unchanged.

| Element | Report use |
| --- | --- |
| Deep Plum `#372633` | Text, hairlines, optional dark masthead |
| Warm Ivory `#F5EFE8` | Restrained masthead surface; ivory text on plum |
| Acid Yellow `#E8F75B` | One short rule interruption, original wordmark accent |
| Soft Lilac `#B6A9CF` | Small section markers and action-group rules |
| Manrope 400 / 700 / 800 | 10pt body; 10.5pt section headings; 21pt company heading |
| IBM Plex Mono 500 | 8pt labels, metadata, evidence IDs and version bindings |
| Approved SVG light / dark | Exact 510:130 proportions; 34mm wide by default; never recreate the name with text |

White is the unprinted paper surface. Plum supplies the text contrast; acid/lilac never carry body copy or status meaning alone. Intelligent Rebellion appears in the acid interruption, Disciplined Mischief in restrained accents, and Structure Interrupted in numbered editorial sections. The result uses alignment and whitespace instead of dashboard cards, badges, charts or large color panels.

Code/CSS is MIT-licensed. **ScaleBob wordmarks, name and identity are not covered by that MIT grant.** The owner permits limited redistribution of the approved assets as part of this toolkit and their use in operating it and producing its reports; see [BRAND-USE.md](../BRAND-USE.md). ScaleBob retains ownership and trademark rights; no unrelated identity use or endorsement is implied. Unmodified Manrope and IBM Plex Mono remain SIL OFL 1.1, with IBM reserved font name Plex. Preserve [NOTICE.txt](../assets/reports/NOTICE.txt), [Manrope-OFL.txt](../assets/reports/Manrope-OFL.txt), [IBM-Plex-Mono-OFL.txt](../assets/reports/IBM-Plex-Mono-OFL.txt) and [asset provenance](../assets/reports/provenance.json).

## Layout and content

A4 portrait, 13mm top / 16mm sides / 14mm bottom margins; flowing layout without fixed heights, clipping, ellipses or content truncation. Body stays 10pt with 1.35 line spacing. The small print footer and page number use CSS page-margin boxes in the reserved bottom margin; older print engines may omit this footer. Long company names and long evidence references wrap. Headings stay with following text; action records avoid internal page breaks where they fit. No requirement to compress a large ledger to one page. Keep limitations even when a report needs another page.

| Report | Input and presentation |
| --- | --- |
| Company Context | Valid schema 0.1 pack. Reuse `founder-summary.md` if supplied; otherwise excerpt existing section prose before claim tables, label it an excerpt, and retain all three canonical files. Show profile version, date and draft/approved status. A supplied summary still requires editorial accuracy review. |
| Workflow 1 | Current validated `intelligence-brief.md`, including evidence IDs, capture coverage and limitations. No new claims or question research. Legacy runs without a concise brief must use the existing report workflow first. |
| Workflow 2 | Current validated `execution-brief.md`, prepared asset paths, decision requests, revision states and caveats. Preparation is not implementation. |
| Workflow 3 | Current completed cycle, existing recurring Markdown plus the current action ledger. Name **every** recorded action under pending, revision requested, approved awaiting execution, deferred, blocked, implemented awaiting verification, completed with recorded verification, rejected, or unknown state. Preserve exact states, revisions, keys and asset links. Empty main states explicitly say none recorded. |

Recurring HTML expands the Markdown decision section using existing ledger data; it does not write decisions or reinterpret outcomes. `verified-local` is labelled synthetic local testing; `operator-verified` remains operator evidence. An execution receipt without verification is not completed/verified work. The remaining comparison, coverage, costs, disabled schedules and limitations come from the existing brief. Larger registers may span pages. Markdown retains its existing bounded brief contract; full ledger remains separate.

Only escaped headings, paragraphs, lists, bold, code and safe links are rendered. Source HTML/scripts are inert. This is a narrow renderer for these briefs, not a general Markdown publication engine. Full detailed reports, source pages and prepared assets remain separate.

## Export an existing saved pack without changing it

Use Python 3.10+ and the **whole authorized toolkit checkout**, including `assets/reports/`. HTML generation uses only the standard library and makes no network requests. Outputs must be in a new private directory outside Git and outside the source package. Replace these illustrative paths with actual private paths:

```bash
python3 scripts/export_branded_report.py export --kind context --source /private/company/context --output /private/reports/context-v1
python3 scripts/export_branded_report.py export --kind intelligence --source /private/company/workflow-1 --output /private/reports/intelligence-v1
python3 scripts/export_branded_report.py export --kind execution --source /private/company/workflow-2 --output /private/reports/execution-v1
python3 scripts/export_branded_report.py export --kind automation --source /private/company/workspace --output /private/reports/recurring-v1
python3 scripts/export_branded_report.py check --source /private/company/workspace --output /private/reports/recurring-v1
```

Open the corresponding `.html` directly. Fonts, CSS, logo and full asset notices are embedded; no internet, CDN or font install is needed. Collapse/expand notices on screen. Notices are omitted from print pages and copied beside each export under `licenses/`; retain that folder with PDF distribution. HTML links open saved supporting files; internet is only relevant if a reader deliberately follows an external evidence link. Supporting files are a selected review subset, **not** a full replacement for the original workflow package. Deep evidence references should be resolved in that complete original package.

Each export copies the brief Markdown unchanged (or the labelled context excerpts), selected supporting files and notices; creates a presentation receipt with source, renderer/asset and output hashes; and confirms the source inventory did not change. `check` reruns the existing source validator and rejects source, asset, renderer or output divergence. Hashes detect changes; they do not authenticate claims or founder identity. Missing/invalid/currentness-failed inputs stop the export. A current W3 brief must match its completed current/successful cycle archive; this exporter never repairs orchestration state.

For revised evidence or renderer assets, create a **new** export directory. Never edit sealed original reports, copy replacement HTML into a historical run, or rewrite its manifest to make a new presentation appear historical. Native future W1/W2/W3 report generation uses the shared renderer at its existing report-generation/checkpoint boundary; Markdown and existing integrity/archive mechanisms remain unchanged. A presentation refresh of saved evidence uses the separate command above, not a rerun of research or orchestration.

## Optional PDF

The default export never imports a PDF/browser library. Browser Print to PDF is an optional manual path: A4 portrait, 100% scale, background graphics on, browser headers/footers off, CSS page margins. Inspect the result; browser pagination varies.

A concrete optional local path uses Playwright and Chromium in a separate environment. Installation may download software, but does not call a data provider or deploy a service:

```bash
python3 -m venv /private/report-tools
/private/report-tools/bin/pip install playwright
/private/report-tools/bin/python -m playwright install chromium
/private/report-tools/bin/python scripts/export_branded_report.py export --kind intelligence --source /private/company/workflow-1 --output /private/reports/intelligence-pdf-v1 --pdf
```

With a supported installed Chromium, add `--browser /path/to/chromium` instead of downloading a browser. Add `--theme dark` only for an intentional plum masthead; it selects the approved reversed wordmark, with the same light paper body. A failed PDF print leaves no sealed partial export. Browser files/settings are local prerequisites, not core toolkit dependencies.

The tested path loads the self-contained HTML into memory, blocks HTTP(S), enables browser offline mode, waits for embedded fonts and prints with CSS A4 geometry. It does not need a web server or browser `file:` access. Other print engines, operating systems and physical printers require their own review. PDF content is selectable; PDF/UA accessibility certification and non-Latin font coverage have not been established.

## AI assistants, chat and orchestration

Any assistant with ordinary local command/file access can run these same export/check commands after obtaining a valid saved pack. This grants no research, spending, execution or schedule authority. No proprietary orchestration integration is required. In ordinary chat, core Markdown/CSV/JSON work remains self-contained; this optional branded export additionally needs the supplied renderer, licensed binary assets and file tools. Text bundles include these instructions and notices, not the font/SVG binaries. Do not substitute a typed logo or claim a PDF was rendered without those capabilities. Return the existing named Markdown files and report branding/PDF as unavailable until a local operator runs the optional exporter. Never invent validation results or strip source limitations to fit a page.

## Review checklist

Render every representative PDF and inspect every page: A4 dimensions, no clipped text, complete limitations, sensible breaks, embedded Manrope/IBM Plex Mono, original SVG proportions, readable 10pt body/8pt references, contrast and whitespace. Test a longer company name and a synthetic register containing all decision/execution states. Exercise HTML with networking disabled, move the export to a new folder, check supporting links, source immutability and presentation currentness. See [release validation](../validation/README.md) for actual results and remaining limits.
