# Founder validation and maintenance

## Quick review

Load all three pack files and any existing approval/history. Tell the reviewer the draft version, research coverage and material limitations. Summarize company-specific conclusions and contradictions; do not recite every row. Ask up to five essential questions already listed in the pack, offering deeper review as optional. The workshop's 3–5 minute target is a goal, not a measured guarantee.

Accept corrections without demanding unnecessary confidential evidence. Record intended strategy as founder-input with a dated, consented local source record. If approval/correction is only simulated in a test, label every related source and output synthetic; never claim real founder confirmation.

## Propose, then approve

1. Preserve the existing pack privately. Build the revised proposal in a separate directory such as `proposals/v2/`; do not overwrite a current pack before showing changes. Keep supporting materials and archive directories outside Git.
2. Keep IDs stable for continuing claims; add IDs for new observations, including contradictory public and founder statements. Preserve source origin on confirmed public claims. Add founder-input evidence for corrections/confirmation, with consent and date. Contradictory public statements remain separate rows and retain their original evidence.
3. For a substantive content save, increment Profile version, set Status to `draft`, set Approved date/by to `not approved`, update Last updated, and prepend a dated changelog row with changed sections and reason. Preserve historical entries and prior approval evidence. Keep review-questions metadata synchronized.
4. Show a concise before/after change summary: changed values, new sources, unresolved conflicts, sensitive/high-risk limitations, and version number. Ask: **“Do you approve company context version N as the intended commercial context, subject to these listed unknowns and evidence limitations?”** Do not interpret silence, a request to edit, or approval of an older version as approval of this proposal.
5. Record explicit approval in a dated local founder-input record with the exact version and scope. Only then set Status to `approved`, Approved date and Last updated to the actual approval date, and Approved by to the founder/authorized reviewer role. Approval alone may finalize the same proposed version; it is not a substantive content revision. Prepend an approval event in the changelog without rewriting the proposal entry. Reference the approval source in an appropriate claim Notes/Source IDs and the review questions. If the reviewer adds substantive changes while approving, show the resulting new proposal and obtain approval of that content.
6. If approval is withheld or absent, retain draft status. A user may explicitly request saving a draft; label it draft and preserve prior files/history. Run the validator on the proposed pack before promoting it as current.

Founder approval establishes intended commercial context. It does not independently verify performance, compliance or security claims. Unresolved material discrepancies remain visible and may block downstream external assertions even in an approved profile.

## Maintain

Start with the current pack rather than researching again from scratch. Confirm the requested area (for example changed priority offering or market). Recheck dated, disputed or decision-critical sources; record actual current access dates and preserve old observations privately. Allocate new source IDs for changed observations; never repurpose a past source ID to mean different evidence.

Archive all three current files in a private version directory, preserve changelog history, and prepare the next numbered draft. Apply the same show-changes and explicit approval gate to substantive changes. Do not carry old approval forward. A non-substantive formatting fix may keep the version but must not change meaning or silently rewrite history.

## Chat and local save behavior

With file access, write complete proposal files to the private destination, run the validator, and report exact paths and changes. Promote a proposal only after the user has seen changes and approved promotion or explicitly requested draft saving. Never silently overwrite pre-existing files; use a separate proposal directory when unsure.

In chat, return complete files with clearly labeled names and no truncation. The user saves them privately and archives their prior version before replacement. If attachments are unsupported, use `markdown`, `csv`, and `markdown` code blocks; preserve CSV quoting and Markdown escapes exactly. If the context window cannot hold the files, request one file at a time and continue; do not manufacture missing history.
