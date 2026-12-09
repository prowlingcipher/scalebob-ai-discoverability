# Publish a separate repository after final release approval

This candidate is local and unpublished. These are future maintainer steps, not actions executed by preparing the ZIP. The original development repository must stay private with its complete history. Participants do not need a fork or GitHub account to use a downloaded ZIP.

## Verify the candidate

Use the separately prepared clean candidate, not a branch of the development repository. Check the release approval and exact candidate commit/archive hash, review `validation/README.md`, `validation/privacy-and-licensing.md`, `release/allowlist.json` and `SHA256SUMS.json`. Run:

```bash
python3 scripts/verify_release.py
python3 -m unittest discover -s tests -v
python3 scripts/build_chat_bundle.py --check
python3 scripts/build_discovery_chat_bundle.py --check
python3 scripts/build_execution_chat_bundle.py --check
python3 scripts/build_automation_chat_bundle.py --check
```

If using the supplied fresh-history Git bundle, clone it locally into a new publishing directory. The bundle contains the candidate's new root history only:

```bash
git clone /absolute/path/scalebob-public-release-candidate.bundle /absolute/path/publish-scalebob
cd /absolute/path/publish-scalebob
git remote remove origin
git rev-list --count HEAD
git log --format=fuller
git remote -v
```

For this candidate the count must be **1**, the author must be the neutral release-preparation identity, and there must be no remote, parent commits or original development refs. Do not add the development repository as an upstream remote. Preserve notices and the asset-use limits. A participant ZIP deliberately has no `.git`; it is for use, not history transfer.

## Create the separate repository and protect main

The proposed distinct name is **`scalebob-ai-discoverability`**, subject to availability in the owner-selected account/organization. Recheck availability immediately before creation; a read-only Not Found response does not reserve a name or prove absence of an inaccessible repository. After explicit owner approval, create a **new, empty** repository with this name. Do not prepopulate README/licence, and initially keep it private while verifying controls. Do not change the development repository. Example commands below contain placeholders to replace; they have not been executed:

```bash
gh repo create YOUR-ORG/scalebob-ai-discoverability --private
# Run in the verified clean publishing checkout, not the development checkout.
git remote add origin https://github.com/YOUR-ORG/scalebob-ai-discoverability.git
git push -u origin main
```

Inspect the destination files and one-commit history before opening access. Through GitHub **Settings → Rules → Rulesets** (or Branches/branch protection where available), create an active rule targeting `main`:

- Require a pull request and at least one approving review; dismiss stale approvals after new commits and require resolved conversations.
- Require the `release-check` status job in `.github/workflows/release-check.yml`, once the first Actions run has actually registered that check. Do not assume a never-run check passed.
- Block force pushes and deletion, restrict bypass/admin exceptions according to organization policy, and keep Actions token permissions read-only. Enable applicable secret scanning and push protection for that repository/account.
- Verify the rule is active and applies to administrators where intended. Feature availability depends on the GitHub plan. If unavailable, stop for the owner's protection/access decision rather than declaring equivalent protection.

The included CI recipe is prepared, not remotely executed in this candidate. It runs standard-library tests, bundle parity and release verification with no credentials, provider calls or scheduled trigger. Record its actual result on the new repository before publication. Rules and required-check names must match that actual run.

Only after the final owner release decision, privacy review, licence review and protection checks, change **that new repository's** visibility to public through its settings, confirm the selected repository name and recheck main protection. Never change the original repository's visibility. Tag/release the approved candidate and attach the universal ZIP plus its SHA-256 receipt. Enable no Pages site, schedule, paid integration or deployment as part of publication. Verify the anonymous download path and ZIP checksums.

## Private materials never follow the release

Do not upload private source-mapping audits, original commits, company packs, raw live answers, account/team receipts, attendee data or review workspaces. The distributable allowlist and hash manifest are authoritative; do not ZIP an entire working directory. Keep only fictional examples. Regenerate all four bundles when canonical instructions change, audit them again, and obtain the required review before a new release.
