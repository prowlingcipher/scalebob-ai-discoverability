# Entirely synthetic discovery example

This example contains fictional businesses, reserved `.example` URLs, authored answer fixtures and simulated context approval. It is not a live engine sample, real company audit, source visit or founder approval. Synthetic charges and elapsed times are fixture values, not performance measurements.

- `input/`: eight reviewed scenario prompts, two synthetic Treg-shaped captures, two manual captures, a supplied fictional source snapshot, five analyst-authored findings and two opportunity hypotheses.
- `worked/`: complete output from the documented offline workflow, including the six deliverables and all supporting files. Four of sixteen planned prompt/engine pairs are captured; no missing answer is simulated. One successful answer has no citations. One opportunity uses a supplied fictional snapshot; the other explicitly requires source inspection.
- [Worked decision brief](worked/discovery-report.md): inspect this before running the example.

Follow [the exact quick-start commands](../../docs/discovery-quickstart.md) to reproduce the example in a fresh directory outside Git. The program refuses to write runs inside Git even in synthetic mode. To check the committed output itself, copy the entire `worked/` directory to a new private directory outside Git, then run:

```sh
python3 scripts/discovery_intelligence.py validate \
  --run /absolute/private/copied-worked-run --require-current-report
```

Do not replace these fixtures with live captures or attendee data. The saved live Treg captures used for regression testing remain outside this repository. No paid provider is required for this example. Structured counts and provenance checks do not certify the analyst's semantic interpretation.

The checked-in worked reports are immutable historical fixtures with recorded hashes. Any implementation-status prose inside those dated artifacts describes their generation context, not the current toolkit. Current generators and instructions route to the implemented Workflows 2/3; Current quick-starts and actual participant authority govern operation. Do not rewrite frozen example evidence to update administrative status.
