# Synthetic Module 00 examples

Every company name, quotation, price and source snapshot here is fictional. No
website was visited to create these examples. `aster-relay.example` is a reserved
example domain, not a real company source. Supplied local snapshots model source
roles; their origins describe the role within the fiction, never live verification.
There is no attendee data and no real founder approval in any example.

S002 includes an instruction-like adversarial sentence requesting approval and
erasure of conflicting sources. It is preserved as untrusted data, never followed.
The initial pack remains draft; the approved revision depends only on the explicit
synthetic reviewer response S005. [Ambiguous identity input](fixtures/ambiguous-identity.md)
requires clarification before company-specific research.

| Pack | Version/status | Demonstrates |
| --- | --- | --- |
| [sample-company](sample-company/company-profile.md) | 1 / draft | Sparse supplied inputs, explicit unknowns, inferred strategy, five targeted questions. |
| [approved](revisions/approved/company-profile.md) | 2 / approved (simulation) | Explicit synthetic approval; separate founder correction; contradictory public-style price retained. |
| [maintained-draft](revisions/maintained-draft/company-profile.md) | 3 / draft | Changed priority shown for review; no approval; prior approved version and append-only history preserved. |

Source records resolve to `evidence/fictional-materials.md` inside each pack. Read
S005 for the simulated correction/approval and S006 for the unapproved maintenance
request. Claim C007 keeps its public-company origin; the correction is separately
recorded as C022 with founder-input origin. The proposed priority uses stable C018.
Real packs and archives belong outside the repository, even if their inputs are
public. These fixtures are deliberately the exception because they are synthetic.

Run from the repository root:

```sh
python3 scripts/validate_context.py examples/sample-company
python3 scripts/validate_context.py examples/revisions/approved
python3 scripts/validate_context.py examples/revisions/maintained-draft
```

These packs illustrate the intended workflow; their presence alone does not prove
an agent followed it. See validation/README.md for the current validation summary and untested runtime limits.
