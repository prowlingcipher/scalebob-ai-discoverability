#!/usr/bin/env python3
"""Validate a module 00 schema 0.1 pack using only the Python standard library.

Usage: python3 scripts/validate_context.py PACK_DIRECTORY
Public API: validate_pack(path) returns a list of readable errors (empty is valid).
This reads local UTF-8 files only: no fetching, commands, model calls, or writes.
Structural validity does not establish truth, consent, identity, or approval.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
import io
from pathlib import Path
import re
from urllib.parse import urlsplit

SCHEMA_VERSION = "0.1"
PROFILE_KEYS = (
    "Schema version", "Profile version", "Company ID", "Canonical domain",
    "Status", "Research date", "Last updated", "Approved date", "Approved by",
    "Research coverage",
)
SECTIONS = (
    "Company identity", "Product intelligence", "Ideal customer profile",
    "Problems and use cases", "Competitive alternatives", "Differentiation and proof",
    "Discoverability objectives", "Source inventory and research gaps",
)
CLAIM_COLUMNS = ("Claim ID", "Field", "Value", "Origin", "Review", "Source IDs", "Notes")
SOURCE_COLUMNS = (
    "source_id", "source_type", "title", "publisher", "locator", "accessed_on",
    "published_on", "access_status", "evidence", "limitations",
)
ORIGINS = {"public-company", "public-independent", "founder-input", "first-party", "inference", "unknown"}
REVIEWS = {"unreviewed", "founder-confirmed", "disputed", "unknown"}
SOURCE_TYPES = {"official-site", "official-docs", "founder-public", "customer-proof", "independent", "competitor", "founder-input", "first-party", "other"}
ACCESS_STATUSES = {"accessed", "snippet-only", "inaccessible", "supplied"}
# This is a provenance check, not a judgment about what a source proves.
SUITABLE_TYPES = {
    "public-company": {"official-site", "official-docs", "founder-public", "customer-proof", "competitor"},
    "public-independent": {"independent", "competitor", "other"},
    "founder-input": {"founder-input"},
    "first-party": {"first-party"},
}
ID_PATTERNS = {"claim": re.compile(r"C[0-9]{3,}"), "source": re.compile(r"S[0-9]{3,}")}
PLACEHOLDER = re.compile(r"<[^>\n]+>|\bYYYY-MM-DD\b|\bTODO\b|\bTBD\b", re.IGNORECASE)


def markdown_cells(line: str) -> list[str]:
    """Split a table row at unescaped pipes, including even/odd backslashes."""
    cells: list[str] = []
    current: list[str] = []
    backslashes = 0
    for char in line.strip():
        if char == "|" and backslashes % 2 == 0:
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
        backslashes = backslashes + 1 if char == "\\" else 0
    cells.append("".join(current).strip())
    if cells and cells[0] == "":
        cells.pop(0)
    if cells and cells[-1] == "":
        cells.pop()
    return [re.sub(r"\\([\\|])", r"\1", cell) for cell in cells]


def _without_fences(text: str) -> list[tuple[int, str]]:
    lines = []
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        match = re.match(r"^\s*(`{3,}|~{3,})", line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence is None:
            lines.append((number, line))
    return lines


def _heading(line: str) -> str | None:
    match = re.match(r"^##\s+(.+?)\s*#*\s*$", line)
    if not match:
        return None
    return re.sub(r"^\d+[.)]\s*", "", match.group(1)).strip()


def _is_date(value: str) -> bool:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _version(value: str) -> int | None:
    if not re.fullmatch(r"[1-9]\d*", value):
        return None
    try:
        return int(value)
    except ValueError:  # Python limits excessively long integer strings.
        return None


def _valid_id(value: str, kind: str) -> bool:
    return bool(ID_PATTERNS[kind].fullmatch(value)) and any(digit != "0" for digit in value[1:])


def _metadata(lines, keys, errors, filename, *, ordered=True):
    values = {}
    positions = []
    for number, line in lines:
        for key in keys:
            if line.startswith(key + ":"):
                if key in values:
                    errors.append(f"{filename}:{number}: duplicate metadata {key}")
                else:
                    values[key] = line[len(key) + 1:].strip()
                    positions.append(key)
    for key in keys:
        if not values.get(key):
            errors.append(f"{filename}: missing or empty metadata {key}")
        elif PLACEHOLDER.search(values[key]):
            errors.append(f"{filename}: unresolved placeholder in {key}")
    if ordered and positions != [key for key in keys if key in values]:
        errors.append(f"{filename}: metadata must appear in schema order")
    return values


def _read_file(pack: Path, filename: str, errors: list[str]) -> str:
    try:
        return (pack / filename).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        errors.append(f"{filename}: cannot read UTF-8 file ({exc.__class__.__name__})")
        return ""


def _sources(text: str, errors: list[str]) -> dict[str, dict[str, str]]:
    sources = {}
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if reader.fieldnames != list(SOURCE_COLUMNS):
            errors.append("sources.csv: header must be exactly " + ",".join(SOURCE_COLUMNS))
            return sources
        for row in reader:
            where = f"sources.csv:{reader.line_num}"
            if None in row or any(value is None for value in row.values()):
                errors.append(f"{where}: expected {len(SOURCE_COLUMNS)} columns")
                continue
            row = {key: value.strip() for key, value in row.items()}
            for key, value in row.items():
                if PLACEHOLDER.search(value):
                    errors.append(f"{where}: unresolved placeholder in {key}")
            sid = row["source_id"]
            if not _valid_id(sid, "source"):
                errors.append(f"{where}: invalid source ID {sid!r}; use S001 etc")
            if sid in sources:
                errors.append(f"{where}: duplicate source ID {sid}")
            else:
                sources[sid] = row
            for key in ("title", "publisher", "locator", "limitations"):
                if not row[key]:
                    errors.append(f"{where}: missing {key}")
            if row["source_type"] not in SOURCE_TYPES:
                errors.append(f"{where}: invalid source_type {row['source_type']!r}")
            if row["access_status"] not in ACCESS_STATUSES:
                errors.append(f"{where}: invalid access_status {row['access_status']!r}")
            if not _is_date(row["accessed_on"]):
                errors.append(f"{where}: accessed_on must be a real ISO date")
            if row["published_on"] != "unknown" and not _is_date(row["published_on"]):
                errors.append(f"{where}: published_on must be a real ISO date or unknown")
            if _is_date(row["accessed_on"]) and _is_date(row["published_on"]) and row["published_on"] > row["accessed_on"]:
                errors.append(f"{where}: published_on is after accessed_on")
            if row["access_status"] == "inaccessible":
                if row["evidence"]:
                    errors.append(f"{where}: inaccessible sources must have empty evidence")
            elif not row["evidence"]:
                errors.append(f"{where}: missing evidence for {row['access_status']} source")
            locator = row["locator"]
            if re.match(r"^https?://", locator, re.I):
                try:
                    parsed = urlsplit(locator)
                    valid_url = bool(parsed.hostname) and not any(c.isspace() for c in locator)
                except ValueError:
                    valid_url = False
                if not valid_url:
                    errors.append(f"{where}: malformed HTTP(S) locator")
            elif row["access_status"] in {"accessed", "snippet-only"}:
                errors.append(f"{where}: local input must use supplied; accessed/snippet-only needs HTTP(S) locator")
            if row["source_type"] in {"founder-input", "first-party"} and row["access_status"] != "supplied":
                errors.append(f"{where}: founder/local input must use supplied status")
    except csv.Error as exc:
        errors.append(f"sources.csv: invalid CSV ({exc})")
    return sources


def _profile(text, sources, errors):
    lines = _without_fences(text)
    first_section = next((i for i, (_, line) in enumerate(lines) if _heading(line)), len(lines))
    metadata = _metadata(lines[:first_section], PROFILE_KEYS, errors, "company-profile.md")
    if metadata.get("Schema version") != SCHEMA_VERSION:
        errors.append("company-profile.md: Schema version must be 0.1")
    if _version(metadata.get("Profile version", "")) is None:
        errors.append("company-profile.md: Profile version must be a positive integer")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", metadata.get("Company ID", "")):
        errors.append("company-profile.md: Company ID must be a lowercase slug")
    domain = metadata.get("Canonical domain", "")
    if domain != "unknown" and not re.fullmatch(r"(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}", domain):
        errors.append("company-profile.md: Canonical domain must be a hostname or unknown")
    status = metadata.get("Status")
    if status not in {"draft", "approved"}:
        errors.append("company-profile.md: Status must be draft or approved")
    for key in ("Research date", "Last updated"):
        if not _is_date(metadata.get(key, "")):
            errors.append(f"company-profile.md: {key} must be a real ISO date")
    research, updated = metadata.get("Research date", ""), metadata.get("Last updated", "")
    if _is_date(research) and _is_date(updated) and updated < research:
        errors.append("company-profile.md: Last updated precedes Research date")
    approved_date, approved_by = metadata.get("Approved date", ""), metadata.get("Approved by", "")
    if status == "draft" and (approved_date != "not approved" or approved_by != "not approved"):
        errors.append("company-profile.md: draft requires both approval fields to be not approved")
    if status == "approved":
        if not _is_date(approved_date) or not approved_by or approved_by.lower() in {"not approved", "unknown", "founder/authorized reviewer"}:
            errors.append("company-profile.md: approved requires an actual approval date and reviewer")
        elif (_is_date(research) and approved_date < research) or (_is_date(updated) and approved_date > updated):
            errors.append("company-profile.md: approval date must be between Research date and Last updated")
    headings = [(i, _heading(line)) for i, (_, line) in enumerate(lines) if _heading(line)]
    expected = list(SECTIONS) + ["Changelog"]
    actual = [title for _, title in headings]
    if actual != expected:
        errors.append("company-profile.md: require all eight fixed sections followed by Changelog, exactly once and in order")
    claims = {}
    for n, (index, title) in enumerate(headings):
        end = headings[n + 1][0] if n + 1 < len(headings) else len(lines)
        block = lines[index + 1:end]
        if title == "Changelog":
            _changelog(block, metadata, errors)
        elif title in SECTIONS:
            _claims(block, title, sources, claims, errors)
    return metadata, claims


def _claims(block, section, sources, claims, errors):
    prefix = f"company-profile.md [{section}]"
    tables = [i for i, (_, line) in enumerate(block) if line.lstrip().startswith("|")]
    if not tables:
        errors.append(f"{prefix}: missing claim table")
        return
    first = tables[0]
    if not any(line.strip() for _, line in block[:first]):
        errors.append(f"{prefix}: missing summary before claim table")
    if markdown_cells(block[first][1]) != list(CLAIM_COLUMNS):
        errors.append(f"{prefix}: claim table must use columns {' | '.join(CLAIM_COLUMNS)}")
        return
    if first + 1 >= len(block) or not _separator(block[first + 1][1], len(CLAIM_COLUMNS)):
        errors.append(f"{prefix}: missing Markdown table separator")
        return
    count = 0
    for number, line in block[first + 2:]:
        if not line.strip():
            continue
        if not line.lstrip().startswith("|"):
            errors.append(f"company-profile.md:{number}: claims must be single-line table rows")
            continue
        cells = markdown_cells(line)
        if len(cells) != len(CLAIM_COLUMNS):
            errors.append(f"company-profile.md:{number}: expected 7 claim columns; escape literal pipes as \\|")
            continue
        count += 1
        row = dict(zip(CLAIM_COLUMNS, cells))
        cid, origin, review = row["Claim ID"], row["Origin"], row["Review"]
        where = f"company-profile.md:{number} ({cid})"
        if not _valid_id(cid, "claim"):
            errors.append(f"{where}: invalid claim ID; use C001 etc")
        if cid in claims:
            errors.append(f"{where}: duplicate claim ID")
        else:
            claims[cid] = row
        for key in ("Field", "Value"):
            if not row[key]:
                errors.append(f"{where}: missing {key}")
            elif PLACEHOLDER.search(row[key]):
                errors.append(f"{where}: unresolved placeholder in {key}")
        if PLACEHOLDER.search(row["Notes"]):
            errors.append(f"{where}: unresolved placeholder in Notes")
        if origin not in ORIGINS:
            errors.append(f"{where}: invalid Origin {origin!r}")
        if review not in REVIEWS:
            errors.append(f"{where}: invalid Review {review!r}")
        if origin == "unknown" and (review != "unknown" or not re.match(r"^unknown\b", row["Value"], re.I)):
            errors.append(f"{where}: unknown origin requires unknown review and explicit unknown value")
        if origin != "unknown" and review == "unknown":
            errors.append(f"{where}: Review unknown requires Origin unknown")
        refs = [value.strip() for value in row["Source IDs"].split(";")] if row["Source IDs"] else []
        if origin != "unknown" and not refs:
            errors.append(f"{where}: nonunknown claims require supporting Source IDs")
        if len(refs) != len(set(refs)):
            errors.append(f"{where}: duplicate source reference")
        for sid in refs:
            if not _valid_id(sid, "source"):
                errors.append(f"{where}: invalid source reference {sid!r}; separate IDs with semicolons")
            elif sid not in sources:
                errors.append(f"{where}: dangling source reference {sid}")
        resolved = [sources[sid] for sid in refs if sid in sources]
        if origin in SUITABLE_TYPES:
            usable = [source for source in resolved if source["access_status"] in {"accessed", "supplied"} and source["evidence"] and source["source_type"] in SUITABLE_TYPES[origin]]
            if not usable:
                errors.append(f"{where}: factual claim lacks appropriate accessed/supplied evidence for {origin}; inaccessible/snippet-only is insufficient")
        if origin == "inference" and resolved and not any(source["access_status"] in {"accessed", "supplied", "snippet-only"} and source["evidence"] for source in resolved):
            errors.append(f"{where}: inference needs an accessible input, not only inaccessible sources")
        if review == "disputed" and not row["Notes"]:
            errors.append(f"{where}: disputed claim needs notes explaining competing observations")
        if review == "founder-confirmed" and not any(
            source["source_type"] == "founder-input"
            and source["access_status"] == "supplied" and source["evidence"]
            for source in resolved
        ):
            errors.append(f"{where}: founder-confirmed needs a supplied founder-input source reference")
    if count == 0:
        errors.append(f"{prefix}: claim table has no rows; record explicit unknowns")


def _separator(line, width):
    cells = markdown_cells(line)
    return len(cells) == width and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def _changelog(block, metadata, errors):
    entries = []
    table_header_seen = False
    for number, line in block:
        if not line.strip():
            continue
        if line.lstrip().startswith("|"):
            cells = markdown_cells(line)
            if [cell.lower() for cell in cells] == ["date", "version", "sections", "why"]:
                table_header_seen = True
                continue
            if _separator(line, 4):
                continue
            if table_header_seen and len(cells) == 4:
                entries.append((number, *cells))
            else:
                errors.append(f"company-profile.md:{number}: Changelog table columns must be Date | Version | Sections | Why")
        else:
            # Also accept a human-readable single-line entry with explicit labels.
            match = re.match(r"^\s*[-*]?\s*(\d{4}-\d{2}-\d{2})\s*(?:—|–|\||:)\s*(?:[vV](?:ersion)?\s*)([1-9]\d*)\s*(?:—|–|\||:)\s*Sections:\s*(.+?)\s*(?:—|–|\||;)\s*Why:\s*(.+)$", line)
            if match:
                entries.append((number, *match.groups()))
            else:
                errors.append(f"company-profile.md:{number}: unrecognized Changelog entry; use Date | Version | Sections | Why table")
    if not entries:
        errors.append("company-profile.md: Changelog requires a dated version/sections/why entry")
        return
    versions = []
    dates = []
    for number, day, version, sections, reason in entries:
        if not _is_date(day):
            errors.append(f"company-profile.md:{number}: Changelog date must be a real ISO date")
        if _version(version) is None:
            errors.append(f"company-profile.md:{number}: Changelog version must be a positive integer")
        if not sections or not reason:
            errors.append(f"company-profile.md:{number}: Changelog requires sections and why")
        versions.append(_version(version))
        dates.append(day)
    if versions[0] != _version(metadata.get("Profile version", "")):
        errors.append("company-profile.md: newest Changelog version must match Profile version")
    if entries[0][1] != metadata.get("Last updated"):
        errors.append("company-profile.md: newest Changelog date must match Last updated")
    if all(version is not None for version in versions) and versions != sorted(versions, reverse=True):
        errors.append("company-profile.md: Changelog versions must be newest first (same-version approval events are allowed)")
    if all(_is_date(day) for day in dates) and dates != sorted(dates, reverse=True):
        errors.append("company-profile.md: Changelog dates must be newest first")


def _questions(text, metadata, claims, errors):
    filename = "review-questions.md"
    lines = _without_fences(text)
    first_section = next((i for i, (_, line) in enumerate(lines) if _heading(line)), len(lines))
    question_meta = _metadata(lines[:first_section], ("Company ID", "Status", "Profile version"), errors, filename, ordered=False)
    for key, value in question_meta.items():
        if value != metadata.get(key):
            errors.append(f"{filename}: {key} does not match company-profile.md")
    sections = [(i, _heading(line)) for i, (_, line) in enumerate(lines) if _heading(line)]
    essentials = []
    optional = []
    changes = []
    for n, (index, title) in enumerate(sections):
        end = sections[n + 1][0] if n + 1 < len(sections) else len(lines)
        block = lines[index + 1:end]
        if title.lower() == "essential questions":
            essentials.append(block)
        elif "optional" in title.lower() or "deeper" in title.lower():
            optional.append(block)
        if "changes" in title.lower() and "approval" in title.lower():
            changes.append(block)
    if len(essentials) != 1:
        errors.append(f"{filename}: require one Essential questions section")
    if len(changes) != 1 or not any(line.strip() for _, line in changes[0]):
        errors.append(f"{filename}: require a changes and approval summary")
    for block in essentials + optional:
        questions = []
        current = None
        for number, line in block:
            if re.match(r"^(?:\d+[.)]|[-*])\s+", line):
                current = [number, line]
                questions.append(current)
            elif current is not None and line.strip():
                current[1] += " " + line.strip()
        if block in essentials and len(questions) > 5:
            errors.append(f"{filename}: at most five essential questions")
        if block in essentials and not questions and metadata.get("Status") == "draft":
            errors.append(f"{filename}: draft needs at least one essential confirmation question")
        for number, question in questions:
            if not re.search(r"\bwhy\b", question, re.I):
                errors.append(f"{filename}:{number}: question must explain Why it matters")
            claim_refs = re.findall(r"\bC\d+\b", question)
            section_ref = re.search(r"\bsection\s+[1-8]\b", question, re.I) or any(section.lower() in question.lower() for section in SECTIONS)
            if not claim_refs and not section_ref:
                errors.append(f"{filename}:{number}: question must link a claim ID or section")
    for cid in set(re.findall(r"\bC\d+\b", text)):
        if cid not in claims:
            errors.append(f"{filename}: dangling claim reference {cid}")


def validate_pack(path: str | Path) -> list[str]:
    """Return all detected structural errors; never mutate or execute pack data."""
    pack = Path(path)
    errors: list[str] = []
    profile = _read_file(pack, "company-profile.md", errors)
    source_text = _read_file(pack, "sources.csv", errors)
    questions = _read_file(pack, "review-questions.md", errors)
    sources = _sources(source_text, errors)
    metadata, claims = _profile(profile, sources, errors)
    _questions(questions, metadata, claims, errors)
    if metadata.get("Status") == "approved":
        # A linked local record is necessary; its authenticity, consent and exact
        # approval wording must still be checked by a human, not a keyword test.
        approval_text = profile.split("## Changelog", 1)[-1] + "\n" + questions
        references = set(re.findall(r"\bS\d+\b", approval_text))
        approved_date = metadata.get("Approved date", "")
        if not any(
            sid in references and source["source_type"] == "founder-input"
            and source["access_status"] == "supplied" and source["evidence"]
            and _is_date(source["accessed_on"])
            and source["accessed_on"] <= approved_date
            for sid, source in sources.items()
        ):
            errors.append("company-profile.md: approved requires a dated supplied founder-input record linked in Changelog or review questions")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path, help="directory containing the three canonical pack files")
    args = parser.parse_args(argv)
    errors = validate_pack(args.pack)
    if errors:
        print(f"INVALID: {len(errors)} structural error(s)")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"VALID: schema {SCHEMA_VERSION}; structural checks passed. Factual truth, consent and actual approval still require human review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
