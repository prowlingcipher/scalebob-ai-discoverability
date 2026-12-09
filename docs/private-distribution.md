# Private starter-kit distribution

This is a proposed structure and recipient-access checklist. No attendee data is processed or distributed by this package.

Keep one universal public toolkit separate from company-specific material. Participants download the same toolkit ZIP; they do not fork the repository. Use one private access-controlled folder/archive per recipient company, not a shared master folder or roster.

```text
organizer-private/                  # never in the toolkit or Git
  delivery-register/               # organizer-only identity/access/consent record
  company-a/
    README-private.md               # intended recipient, scope, approval state, date
    context/                        # company-profile.md, sources.csv, review-questions.md
    workflow-1/                     # complete run, evidence, original answers, reports
    workflow-2/                     # complete upstream snapshot, assets, history
    automation-workspace/           # only if actually prepared for this recipient
    checksums.json
    limitations-and-review-questions.md
  company-b/                        # different permissions; never bundled with company-a
```

Only include stages that exist. Do not fabricate completed runs to fill the structure. The company remains the owner of its actual decisions, provider account and budget. Imported context may be a draft; a starter pack is not blanket founder approval. Complete files and original evidence must stay together for integrity/currentness checks.

## Before delivery

- Confirm the company/recipient identity and authorized contact privately; avoid collecting unnecessary personal data.
- Confirm permission to process and share these particular company sources, transcripts and AI-answer captures through the selected service. The toolkit/brand licence does not grant rights over them.
- Match the folder to the intended company; check for cross-company content, sibling directories, backups, old exports, credentials, account/billing identifiers and unnecessary internal notes.
- Preserve full evidence required by the contracts; when a raw receipt contains sensitive account metadata needed for integrity, keep the full pack only in an appropriately authorized restricted channel. A redacted review copy must be explicitly marked as a subset, never resealed as the original validated pack.
- Validate the pack and its review status, compare checksums, and privately list limitations/next decisions. Do not include a real key or reusable credential; each participant connects their own account.

## Recipient access

- Prefer named-recipient access with sign-in and least privilege; disable anonymous/public links, search indexing and resharing where supported. A ZIP attachment is not encrypted merely because it is zipped.
- Verify access with an intended recipient or a suitable test account, and verify that an unrelated account cannot open the folder or enumerate sibling companies. Do not grant a shared parent directory to everyone.
- If using an encrypted archive, use an approved encryption tool and deliver its key through a separate authorized channel; this toolkit does not implement encryption or identity verification.
- State expiry, retention, revocation contact and backup expectations. Confirm whether the recipient may upload the pack into their chosen AI service and what that service retains.
- Send only the intended company's link/archive and the universal toolkit link/checksum. Record delivery/acknowledgment in the private register, not public Git.
- After receipt, ask the recipient to verify the intended company, complete files, checksum/currentness and draft/approval state. Revoke erroneous access promptly; issue a corrected version rather than overwriting history silently.

Never put provider billing/team receipts into a broadly shared workshop folder. Recurring workspaces need persistent restricted storage and controlled backup, not transient public attachment URLs. Later updates should retain version history and explain changes; approval cannot be transferred automatically to revised evidence or assets.
