#!/usr/bin/env python3
"""Offline Buyer Discovery Intelligence workflow. No network or paid API access.

Run --help for commands. Raw evidence and frozen context/prompts are immutable;
analysts supply findings and inspected-source evidence, never the scripts.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import contextmanager
import csv
from datetime import date, datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import urlsplit

from discovery_contract import (SCHEMA_VERSION, PROMPT_COLUMNS, FINDING_COLUMNS,
                                CITATION_COLUMNS, PROMPT_CLASSES, STAGES, STATUSES)
from discovery_capture import normalize_capture, canonical_page
from validate_context import validate_pack, markdown_cells
from discovery_research import validate_research, configuration, artifact
from discovery_brief import EMPTY_BRIEF, validate_brief, render_brief, brief_html
from report_presentation import company_name

PACK_FILES = ("company-profile.md", "sources.csv", "review-questions.md")


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("non-finite JSON number")))


def write_new(path, data, *, readonly=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(data)
    path.chmod(0o400 if readonly else 0o600)


def replace_file(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".write-")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def private_destination(path):
    path = Path(path).resolve()
    for parent in (path, *path.parents):
        git = parent / ".git"
        require(not (git.is_file() or (git / "HEAD").is_file()),
                "Run directories must be outside Git, including synthetic runs")
    return path


def local_file(root, relative):
    require(isinstance(relative, str) and relative, "Missing artifact path")
    path = root / relative
    require(not Path(relative).is_absolute() and path.resolve().is_relative_to(root.resolve()),
            "Artifact path escapes run directory")
    require(not path.is_symlink(), "Symlink artifacts are not supported")
    return path


def read_csv(path, columns):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        require(reader.fieldnames == list(columns), f"{Path(path).name}: header must be {','.join(columns)}")
        rows = list(reader)
    for row in rows:
        require(None not in row and all(v is not None for v in row.values()), "Malformed CSV row")
        for key in row:
            if key not in {"exact_prompt", "evidence_excerpt", "evidence"}:
                row[key] = row[key].strip()
    return rows


def csv_bytes(columns, rows=()):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def refs(value):
    return [part.strip() for part in value.split(";") if part.strip()]


def identifier(value, prefix=None):
    pattern = rf"{prefix}[0-9]{{3,}}" if prefix else r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}"
    require(bool(re.fullmatch(pattern, value)), f"Invalid identifier: {value!r}")


def normalized_words(text):
    return " ".join(re.findall(r"[^\W_]+", text.casefold()))


def contains_alias(text, aliases):
    words = " " + normalized_words(text) + " "
    return any(" " + normalized_words(alias) + " " in words for alias in aliases if normalized_words(alias))


def context_data(path, *, exploratory=False, aliases=()):
    errors = validate_pack(path)
    require(not errors, "Invalid Module 00 schema 0.1 context: " + "; ".join(errors))
    profile = (path / "company-profile.md").read_text(encoding="utf-8-sig")
    metadata = {}
    for line in profile.split("\n#", 1)[0].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            metadata[k] = v.strip()
    claims = {}
    for line in profile.splitlines():
        if line.lstrip().startswith("|"):
            cells = markdown_cells(line)
            if len(cells) == 7 and re.fullmatch(r"C\d{3,}", cells[0]):
                claims[cells[0]] = dict(zip(("id", "field", "value", "origin", "review", "sources", "notes"), cells))
    with (path / "sources.csv").open(encoding="utf-8-sig", newline="") as handle:
        sources = {row["source_id"]: row for row in csv.DictReader(handle)}
    known = lambda v: bool(v.strip()) and not re.match(r"^(unknown|ambiguous|unconfirmed)\b", v, re.I)
    brands = [c["value"] for c in claims.values() if re.fullmatch(r"brand|company name|legal name", c["field"], re.I) and known(c["value"])]
    require(brands and metadata.get("Canonical domain") != "unknown", "Unresolved or ambiguous company identity: confirm brand and canonical domain first")
    require(not any(re.search(r"\b(ambiguous|unconfirmed)\b", b, re.I) for b in brands), "Ambiguous company identity")
    require(exploratory or metadata.get("Status") == "approved", "Draft context requires --exploratory and an explicit narrow --scope")
    required = {
        "product": r"offering|primary product|product (?:description|category)|solution category",
        "ICP": r"\b(?:ideal customer profile|ICP|persona|(?:priority|target) audience|decision[ -]maker|buyer role|customer segment|target customer|buyer persona)\b",
        "market": r"geograph|target market|target region|target country|territor",
        "language": r"(?:target|primary|commercial) language",
    }
    missing = [name for name, pattern in required.items() if not any(re.search(pattern, c["field"], re.I) and known(c["value"]) and c['review'] != 'disputed' for c in claims.values())]
    require(exploratory or not missing, "Missing context " + ", ".join(missing) + "; confirm it or use --exploratory --scope")
    target_aliases = [*brands, metadata["Canonical domain"], *aliases]
    for c in claims.values():
        if re.search(r"alias", c["field"], re.I) and known(c["value"]):
            target_aliases.extend(x.strip() for x in re.split(r"[;,]", c["value"]) if x.strip())
    return {"metadata": metadata, "claims": claims, "sources": sources,
            "aliases": sorted(set(target_aliases)), "missing_context": missing}


def validate_prompts(prompts, context, research_ids=()):
    require(prompts, "Prompt library is empty")
    seen = set()
    for p in prompts:
        pid = p["prompt_id"]
        identifier(pid, "P")
        require(pid not in seen, "Duplicate prompt_id")
        seen.add(pid)
        for k in ("exact_prompt", "product", "persona", "target_market", "language", "priority_rationale"):
            require(p[k].strip(), f"{pid}: missing {k}; use an explicit exploratory scope where needed")
        require(p["prompt_class"] in PROMPT_CLASSES and p["stage"] in STAGES, f"{pid}: invalid prompt class/stage")
        require(p["priority"] in {"high", "medium", "low"}, f"{pid}: invalid priority")
        require(p["review_status"] == "reviewed", f"{pid}: prompt must be reviewed before freezing")
        require(p["evidence_kind"] in {"inferred", "evidence-derived"}, f"{pid}: invalid evidence_kind")
        for cid in refs(p["context_claim_ids"]):
            require(cid in context["claims"], f"{pid}: dangling context claim {cid}")
        for sid in refs(p["evidence_refs"]):
            require(sid in context["sources"] or sid in research_ids, f"{pid}: unknown evidence reference {sid}; register source in context or question research")
        require(p["evidence_kind"] != "evidence-derived" or p["evidence_refs"], f"{pid}: evidence-derived prompt needs source references")
        require(not re.search(r"\b(?:\d[\d,.]*\s+(?:monthly searches|queries per month)|(?:search volume|prompt volume|AI demand)\s*[:=]\s*\d)", p["priority_rationale"], re.I), f"{pid}: demand/volume claims are outside this contract")
        if p["prompt_class"] == "unbranded":
            require(p["stage"] in {"problem", "category", "constraint"}, f"{pid}: unbranded prompt has branded stage")
            require(not contains_alias(p["exact_prompt"], context["aliases"]), f"{pid}: target alias in unbranded prompt")
        if p["prompt_class"] == "branded":
            require(p["stage"] in {"brand-factual", "brand-criterion"}, f"{pid}: branded stage required")
            require(contains_alias(p["exact_prompt"], context["aliases"]), f"{pid}: branded probe must name the target")


def snapshot_context(source, dest):
    paths = set(PACK_FILES)
    external = []
    with (source / "sources.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            relative = row["locator"].split("#", 1)[0]
            if not re.match(r"^[a-z]+://", relative, re.I):
                p = source / relative
                if not Path(relative).is_absolute() and p.is_file() and p.resolve().is_relative_to(source.resolve()):
                    paths.add(relative)
                else:
                    external.append({"source_id": row["source_id"], "locator": row["locator"],
                                     "limitation": "Supporting local material was not snapshotted: unavailable, absolute, or outside the context pack. The source-register excerpt is frozen; full supporting content is not."})
    hashes = {}
    for relative in sorted(paths):
        data = (source / relative).read_bytes()
        write_new(dest / relative, data, readonly=True)
        hashes["context/" + relative] = digest(data)
    return hashes, external


def init_run(args):
    run = private_destination(args.run)
    require(not run.exists(), "Run already exists; import incrementally or fork to a new directory")
    identifier(args.run_id)
    require(args.scope.strip(), "Explicit commercial scope required")
    context = context_data(args.context, exploratory=args.exploratory, aliases=args.alias)
    prompts = read_csv(args.prompts, PROMPT_COLUMNS)
    mode, research_dir = getattr(args, "mode", None), getattr(args, "research", None)
    require(not mode or research_dir, "Execution modes require --research with recorded evidence/limitations before prompts are frozen")
    require(not research_dir or mode, "Choose --mode workshop or comprehensive with question research")
    research = read_json(research_dir / "question-research.json") if research_dir else None
    research_ids = validate_research(research, research_dir, prompts, context) if research else ()
    validate_prompts(prompts, context, research_ids)
    require(args.engines and len(set(args.engines)) == len(args.engines), "Choose distinct engines")
    for engine in args.engines:
        identifier(engine)
    config = configuration(mode, prompts, args.engines, getattr(args, "plan_note", "")) if mode else None
    run.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".discovery-init-", dir=run.parent))
    try:
        hashes, external = snapshot_context(args.context, temp / "context")
        prompt_data = args.prompts.read_bytes()
        write_new(temp / "buyer-prompts.csv", prompt_data, readonly=True)
        hashes["buyer-prompts.csv"] = digest(prompt_data)
        if research is not None:
            paths = {"question-research.json", *(s["artifact"] for s in research["signals"]), *(a["artifact"] for a in research["attempts"] if a.get("artifact"))}
            for relative in sorted(paths):
                data = artifact(research_dir, relative).read_bytes()
                target = "research/" + relative
                write_new(temp / target, data, readonly=True)
                hashes[target] = digest(data)
            config_bytes = json_bytes(config)
            write_new(temp / "workflow-config.json", config_bytes, readonly=True)
            hashes["workflow-config.json"] = digest(config_bytes)
            write_new(temp / "brief-input.json", json_bytes(EMPTY_BRIEF))
        manifest = {"schema_version": SCHEMA_VERSION, "run_id": args.run_id,
                    "company_id": context["metadata"]["Company ID"], "canonical_domain": context["metadata"]["Canonical domain"], "profile_version": context["metadata"]["Profile version"],
                    "context_schema_version": "0.1", "context_status": context["metadata"]["Status"],
                    "scope": args.scope, "exploratory": args.exploratory, "synthetic": args.synthetic,
                    "created_at": now(), "status": "blocked-no-observations", "engines": args.engines,
                    "aliases": context["aliases"], "frozen_hashes": hashes,
                    "external_context_evidence": external,
                    "prompt_fingerprint": digest(prompt_data), "observations": [], "evidence": {},
                    "reviewed_observations": [], "reports": [], "parent_run_id": None,
                    "limitations": ["Structural checks do not establish facts, human approval, consent or session isolation.",
                                    "No demand measurement; no causal attribution or general visibility score."]}
        if config:
            manifest["workflow_config"] = config
        write_new(temp / "run-manifest.json", json_bytes(manifest))
        write_new(temp / "observations.jsonl", b"")
        write_new(temp / "findings.csv", csv_bytes(FINDING_COLUMNS))
        write_new(temp / "citation-opportunities.csv", csv_bytes(CITATION_COLUMNS))
        temp.rename(run)
    except Exception:
        shutil.rmtree(temp)
        raise
    render_report(run)
    return run


@contextmanager
def run_lock(run):
    lock = run / ".write.lock"
    try:
        handle = lock.open("x")
    except FileExistsError:
        raise ValueError("Run has another writer or interrupted operation; inspect .write.lock before recovery") from None
    try:
        handle.close()
        yield
    finally:
        lock.unlink()


def load_run(run):
    run = private_destination(run)
    m = read_json(run / "run-manifest.json")
    require(isinstance(m, dict), "Run manifest must be an object")
    require(m.get("schema_version") == SCHEMA_VERSION, "Unsupported run schema")
    require(isinstance(m.get("frozen_hashes"), dict) and isinstance(m.get("observations"), list), "Malformed run manifest")
    for relative, expected in m["frozen_hashes"].items():
        require(digest(local_file(run, relative).read_bytes()) == expected, f"Frozen context/prompt changed: {relative}")
    context = context_data(run / "context", exploratory=m["exploratory"], aliases=m["aliases"])
    for key, metadata_key in (("company_id", "Company ID"), ("profile_version", "Profile version"), ("context_status", "Status"), ("canonical_domain", "Canonical domain")):
        require(m[key] == context['metadata'][metadata_key], f"Manifest {key} differs from frozen Module 00 context")
    require(m.get('context_schema_version') == '0.1', 'Manifest context schema must match Module 00 schema 0.1')
    prompts = read_csv(run / "buyer-prompts.csv", PROMPT_COLUMNS)
    research_ids = ()
    require(("workflow_config" in m) == ("workflow-config.json" in m["frozen_hashes"]), "Frozen mode and manifest configuration must agree")
    if "workflow_config" in m:
        config = read_json(run / "workflow-config.json")
        require(config == m["workflow_config"], "Manifest config differs from frozen execution mode")
        require(config == configuration(config["mode"], prompts, m["engines"], config["plan_note"]), "Invalid mode configuration")
        research = read_json(run / "research/question-research.json")
        research_ids = validate_research(research, run / "research", prompts, context)
        required_hashes = {"workflow-config.json", "research/question-research.json", *("research/" + s["artifact"] for s in research["signals"]), *("research/" + a["artifact"] for a in research["attempts"] if a.get("artifact"))}
        require(required_hashes <= m["frozen_hashes"].keys(), "Research/config artifacts must be frozen")
    validate_prompts(prompts, context, research_ids)
    observations = []
    for entry in m["observations"]:
        raw = local_file(run, entry["raw_ref"]).read_bytes()
        require(digest(raw) == entry["raw_sha256"], "Raw capture integrity hash mismatch")
        data = local_file(run, entry["normalized_ref"]).read_bytes()
        require(digest(data) == entry["normalized_sha256"], "Normalized observation integrity hash mismatch")
        o = json.loads(data)
        require(o["observation_id"] == entry["observation_id"], "Observation ID mismatch")
        require(o["status"] in STATUSES, "Invalid observation status")
        observations.append(o)
    aggregate = [json.loads(line) for line in (run / "observations.jsonl").read_text().splitlines() if line.strip()]
    require(aggregate == observations, "observations.jsonl differs from immutable observation records")
    for record in m["evidence"].values():
        require(digest(local_file(run, record["path"]).read_bytes()) == record["sha256"], "Evidence integrity hash mismatch")
    return m, context, prompts, observations


def import_capture(args):
    run = private_destination(args.run)
    with run_lock(run):
        m, _, prompts, observations = load_run(run)
        identifier(args.observation_id, "O")
        require(args.observation_id not in {o["observation_id"] for o in observations}, "Duplicate observation ID")
        p = next((p for p in prompts if p["prompt_id"] == args.prompt_id), None)
        require(p is not None, "Unknown prompt_id")
        require(args.repeat_index > 0, "repeat_index must be positive")
        raw = args.capture.read_bytes()
        raw_hash = digest(raw)
        require(raw_hash not in {e["raw_sha256"] for e in m["observations"]}, "Duplicate raw capture; do not count a replay as a new observation")
        o = normalize_capture(read_json(args.capture), observation_id=args.observation_id,
                              prompt_id=args.prompt_id, exact_prompt=p["exact_prompt"], repeat_index=args.repeat_index)
        require(o["engine"] in m["engines"], "Engine not in frozen run plan; fork a new run")
        require(not any(x["prompt_id"] == args.prompt_id and x["engine"] == o["engine"] and x["repeat_index"] == args.repeat_index for x in observations), "Duplicate prompt/engine/repeat; assign a new repeat-index for an actual new draw")
        gateway = o.get("gateway_call_id")
        require(not gateway or not any(x.get("gateway_call_id") == gateway for x in observations), "Duplicate gateway call; do not count a replay twice")
        raw_ref = f"raw/{raw_hash}.json"
        normalized_ref = f"captures/{args.observation_id}.json"
        o.update({"prompt_class": p["prompt_class"], "stage": p["stage"], "target_market": p["target_market"],
                  "prompt_language": p["language"], "capture_artifact_ref": raw_ref, "raw_sha256": raw_hash,
                  "imported_at": now(), "synthetic": m["synthetic"]})
        normalized = json_bytes(o)
        write_new(run / raw_ref, raw, readonly=True)
        write_new(run / normalized_ref, normalized, readonly=True)
        observations.append(o)
        aggregate = b"".join((json.dumps(x, ensure_ascii=False, allow_nan=False) + "\n").encode() for x in observations)
        replace_file(run / "observations.jsonl", aggregate)
        m["observations"].append({"observation_id": args.observation_id, "raw_ref": raw_ref, "raw_sha256": raw_hash,
                                  "normalized_ref": normalized_ref, "normalized_sha256": digest(normalized)})
        m["status"] = "captured-needs-analysis" if any(x["status"] == "success" for x in observations) else "blocked-no-successful-observations"
        replace_file(run / "run-manifest.json", json_bytes(m))
    return o


def add_evidence(args):
    run = private_destination(args.run)
    with run_lock(run):
        m, _, _, _ = load_run(run)
        identifier(args.evidence_id, "E")
        require(args.evidence_id not in m["evidence"], "Duplicate evidence ID; preserve prior evidence")
        urlsplit(args.url)  # parsing errors are reported by the common CLI error path
        require(urlsplit(args.url).scheme in {"http", "https"} and urlsplit(args.url).hostname, "Evidence needs original HTTP(S) source URL")
        date.fromisoformat(args.accessed_on)
        require(args.publisher.strip(), "Evidence publisher required")
        data = args.file.read_bytes()
        require(bool(data.decode("utf-8").strip()), "Evidence snapshot must contain UTF-8 text")
        relative = f"evidence/{args.evidence_id}.txt"
        write_new(run / relative, data, readonly=True)
        m["evidence"][args.evidence_id] = {"path": relative, "sha256": digest(data), "url": args.url,
                                          "publisher": args.publisher, "accessed_on": args.accessed_on,
                                          "access_status": args.access_status, "registered_at": now()}
        replace_file(run / "run-manifest.json", json_bytes(m))


def strings(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings(v)]
    return []


def citation_rows(o):
    return [row for key in ("provider_sources", "citation_pills", "markdown_links", "image_links", "displayed_citations", "retrieved_links")
            for row in (o.get(key) or []) if isinstance(row, dict)]


def checked_analysis(run, m, context, prompts, observations):
    findings = read_csv(run / "findings.csv", FINDING_COLUMNS)
    citations = read_csv(run / "citation-opportunities.csv", CITATION_COLUMNS)
    obs = {o["observation_id"]: o for o in observations}
    prompt_ids = {p["prompt_id"] for p in prompts}
    seen = set()
    for f in findings:
        fid = f["finding_id"]
        identifier(fid, "F")
        require(fid not in seen, "Duplicate finding ID")
        seen.add(fid)
        linked = refs(f["observation_ids"])
        require(linked and len(linked) == len(set(linked)) and all(i in obs for i in linked), f"{fid}: invalid observation references")
        require(set(refs(f["prompt_ids"])) == {obs[i]["prompt_id"] for i in linked}, f"{fid}: prompt references must match observations")
        require(set(refs(f["prompt_ids"])) <= prompt_ids, f"{fid}: unknown prompt")
        require(f["brand"] and f["interpretation"] and f["uncertainty"], f"{fid}: brand, interpretation and uncertainty required")
        require(f["entity_type"] in {"vendor", "integration", "publisher", "image", "ambiguous"}, f"{fid}: invalid entity_type")
        require(f["mention_scope"] in {"answer", "source-only", "ui"}, f"{fid}: invalid mention_scope")
        require(f["mention"] in {"yes", "no", "unknown"} and f["recommendation"] in {"yes", "no", "conditional", "unknown"}, f"{fid}: invalid mention/recommendation")
        positive_rec = f["recommendation"] in {"yes", "conditional"}
        require(not positive_rec or (f["mention_scope"] == "answer" and f["entity_type"] == "vendor" and f["mention"] == "yes"), f"{fid}: source-only, UI, ambiguous or non-vendor entities cannot establish recommendations")
        field = f["evidence_field"]
        require(field in {"raw_answer", "markdown", "provider_sources", "citation_pills", "follow_up_form", "retrieved_links"}, f"{fid}: invalid evidence_field")
        require(f["mention_scope"] != "answer" or field in {"raw_answer", "markdown"}, f"{fid}: answer finding needs answer evidence")
        excerpt = f["evidence_excerpt"]
        require(excerpt.strip(), f"{fid}: exact evidence excerpt required")
        for oid in linked:
            require(any(excerpt in text for text in strings(obs[oid].get(field))), f"{fid}: excerpt is not present in {oid}.{field}")
            require(obs[oid]["status"] in {"success", "partial"}, f"{fid}: failed/no-answer observations cannot support brand findings")
        if f["mention"] == "yes" and f["mention_scope"] == "answer" and f["entity_type"] != "ambiguous":
            require(contains_alias(excerpt, [f["brand"]]), f"{fid}: brand is missing from supporting excerpt; flag unresolved alias as ambiguous")
        if f["explicit_rank"]:
            rank = int(f["explicit_rank"])
            require(rank > 0 and re.search(rf"(?:rank(?:ed)?\s*(?:number\s*)?#?\s*{rank}\b|#{rank}\b|number\s+{rank}\b)", excerpt, re.I), f"{fid}: explicit rank requires rank wording; list order is insufficient")
        all_citations = {r.get("row_id") for oid in linked for r in citation_rows(obs[oid])}
        require(set(refs(f["citation_refs"])) <= all_citations, f"{fid}: dangling citation reference")
        require(set(refs(f["context_claim_ids"])) <= set(context["claims"]), f"{fid}: dangling context claim")
        require(f["claim_assessment"] in {"not-checked", "consistent", "mismatch", "disputed", "unknown"}, f"{fid}: invalid claim assessment")
        require(f["claim_assessment"] == "not-checked" or f["context_claim_ids"], f"{fid}: claim assessment needs Module 00 claim IDs")
    source_ids = set()
    for c in citations:
        sid = c["source_id"]
        identifier(sid, "U")
        require(sid not in source_ids, "Duplicate source ID")
        source_ids.add(sid)
        linked = refs(c["observation_ids"])
        require(linked and all(i in obs for i in linked), f"{sid}: invalid observation references")
        require(urlsplit(c["url"]).scheme in {"http", "https"} and urlsplit(c["url"]).hostname, f"{sid}: HTTP(S) source URL required")
        for oid in linked:
            require(any(canonical_page(r.get("url", "")) == canonical_page(c["url"]) for r in citation_rows(obs[oid]) if r.get("url")), f"{sid}: source URL not returned by {oid}")
        require(c["access_status"] in {"uninspected", "blocked", "accessed", "supplied"}, f"{sid}: invalid access status")
        require(c["target_presence"] in {"unknown", "present", "absent"}, f"{sid}: invalid target presence")
        require(c["limitations"] and c["source_type"], f"{sid}: limitations/source_type required")
        require(c["priority"] in {"high", "medium", "low"}, f"{sid}: invalid priority")
        require(set(refs(c["finding_ids"])) <= seen and set(refs(c["context_claim_ids"])) <= set(context["claims"]), f"{sid}: dangling finding/claim reference")
        if c["opportunity_hypothesis"]:
            require(c["next_action"] and c["priority_rationale"] and c["finding_ids"], f"{sid}: opportunity needs finding references, rationale and next action")
        if c["access_status"] in {"uninspected", "blocked"}:
            require(not c["evidence"] and not c["evidence_ref"] and c["target_presence"] == "unknown" and not c["mentioned_brands"], f"{sid}: uninspected/blocked source cannot establish page evidence or brand presence")
            require(c["accessed_on"] in {"", "unknown"}, f"{sid}: no inspected date for uninspected source")
        else:
            record = m["evidence"].get(c["evidence_ref"])
            require(record is not None, f"{sid}: register an evidence snapshot first")
            require(canonical_page(record["url"]) == canonical_page(c["url"]), f"{sid}: snapshot URL mismatch")
            require(record["accessed_on"] == c["accessed_on"] and record["access_status"] == c["access_status"], f"{sid}: snapshot provenance mismatch")
            text = local_file(run, record["path"]).read_text()
            require(c["evidence"].strip() and c["evidence"] in text, f"{sid}: evidence excerpt not in snapshot")
            for brand in refs(c["mentioned_brands"]):
                require(contains_alias(text, [brand]), f"{sid}: named brand not in snapshot")
            if c["target_presence"] != "unknown":
                present = contains_alias(text, context["aliases"])
                require(present == (c["target_presence"] == "present"), f"{sid}: target presence contradicts supplied snapshot; only bounded inspected text can be asserted")
    return findings, citations


def calculate_counts(m, prompts, observations, findings):
    groups = {}
    for engine in m["engines"]:
        for p in prompts:
            key = (engine, p["stage"], p["prompt_class"])
            g = groups.setdefault(key, {"engine": engine, "stage": p["stage"], "prompt_class": p["prompt_class"], "planned_pairs": 0,
                                       "attempted": 0, "success": 0, "partial": 0, "failed": 0, "no-answer": 0, "reviewed_success": 0,
                                       "owned_ordinary_link_answers": 0, "owned_manual_displayed_citation_answers": 0, "owned_provider_source_candidate_answers": 0})
            g["planned_pairs"] += 1
    by_id = {o["observation_id"]: o for o in observations}
    for o in observations:
        g = groups[(o["engine"], o["stage"], o["prompt_class"])]
        g["attempted"] += 1
        g[o["status"]] += 1
        if o["status"] == "success" and o["observation_id"] in m["reviewed_observations"]:
            g["reviewed_success"] += 1
        if o["status"] == "success" and o["prompt_class"] == "unbranded":
            domain = m["canonical_domain"].casefold()
            for field, counter in (("markdown_links", "owned_ordinary_link_answers"), ("displayed_citations", "owned_manual_displayed_citation_answers"), ("provider_sources", "owned_provider_source_candidate_answers")):
                hosts = [(urlsplit(row.get("url", "")).hostname or "").casefold() for row in o.get(field) or []]
                if any(host == domain or host.endswith("." + domain) for host in hosts):
                    g[counter] += 1
    brands = defaultdict(lambda: {"mentions": set(), "recommendations": set(), "conditional": set()})
    for f in findings:
        if f["entity_type"] != "vendor" or f["mention_scope"] != "answer":
            continue
        for oid in refs(f["observation_ids"]):
            o = by_id[oid]
            if o["status"] != "success" or o["prompt_class"] != "unbranded":
                continue
            key = (o["engine"], o["stage"], f["brand"].casefold())
            if f["mention"] == "yes":
                brands[key]["mentions"].add(oid)
            if f["recommendation"] == "yes":
                brands[key]["recommendations"].add(oid)
            if f["recommendation"] == "conditional":
                brands[key]["conditional"].add(oid)
    stats = {"planned_pairs": len(prompts) * len(m["engines"]), "attempted": len(observations),
             **{s: sum(o["status"] == s for o in observations) for s in STATUSES},
             "completed_pairs": len({(o["prompt_id"], o["engine"]) for o in observations if o["status"] == "success"}),
             "success_without_citations": sum(o["status"] == "success" and o.get("no_citations") is True for o in observations),
             "known_cost_usd": round(sum(o.get("cost_usd") or 0 for o in observations), 8),
             "cost_unknown_records": sum(o.get("cost_usd") is None for o in observations),
             "known_elapsed_ms": sum(o.get("elapsed_ms") or 0 for o in observations),
             "latency_unknown_records": sum(o.get("elapsed_ms") is None for o in observations),
             "groups": list(groups.values()),
             "brands": [{"engine": k[0], "stage": k[1], "brand": k[2], **{label: len(ids) for label, ids in value.items()},
                         "denominator": groups[(k[0], k[1], "unbranded")]["success"]} for k, value in sorted(brands.items())]}
    return stats


def source_candidates(observations):
    """Group inspection candidates by page without conflating link provenance."""
    pages = {}
    for o in observations:
        for layer in ("provider_sources", "citation_pills", "markdown_links", "image_links", "displayed_citations", "retrieved_links"):
            for row in o.get(layer) or []:
                if not row.get("url"):
                    continue
                key = canonical_page(row["url"])
                item = pages.setdefault(key, {"url": key, "observations": set(), "layers": set(), "refs": set()})
                item["observations"].add(o["observation_id"])
                item["layers"].add(layer)
                item["refs"].add(row["row_id"])
    return sorted(pages.values(), key=lambda item: (-len(item["observations"]), item["url"]))


def cell(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "\\|").replace("\n", " ")


def report_fingerprint(run, m):
    inputs = {key: m.get(key) for key in ("run_id", "company_id", "profile_version", "context_status", "canonical_domain", "context_schema_version", "scope", "exploratory", "synthetic", "engines", "aliases", "frozen_hashes", "external_context_evidence", "observations", "evidence", "reviewed_observations", "parent_run_id")}
    inputs["findings_sha256"] = digest((run / "findings.csv").read_bytes())
    inputs["citations_sha256"] = digest((run / "citation-opportunities.csv").read_bytes())
    if "workflow_config" in m:
        inputs["workflow_config"] = m["workflow_config"]
        inputs["brief_input_sha256"] = digest((run / "brief-input.json").read_bytes())
    return digest(json.dumps(inputs, sort_keys=True, ensure_ascii=False, allow_nan=False).encode())


def render_report(run):
    run = private_destination(run)
    with run_lock(run):
        m, context, prompts, observations = load_run(run)
        findings, citations = checked_analysis(run, m, context, prompts, observations)
        config = m.get("workflow_config", {})
        brief_data = read_json(run / "brief-input.json") if config else None
        if config:
            validate_brief(brief_data, findings, citations, context["claims"])
        counts = calculate_counts(m, prompts, observations, findings)
        m["counts"] = counts
        m["status"] = "blocked-no-successful-observations" if not counts["success"] else "exploratory-evidence-review"
        lines = ["# Buyer discovery intelligence — exploratory decision brief", "",
                 "**ENTIRELY SYNTHETIC EXAMPLE — no real engine/company observations.**" if m["synthetic"] else "**Private observations — exploratory sample; not representative visibility or buyer demand.**", "",
                 f"Run: `{m['run_id']}` · Company: `{m['company_id']}` · Profile version: {m['profile_version']} (Module 00 schema 0.1, {m['context_status']}).",
                 f"Generated: {now()}. Scope: {cell(m['scope'])}", "",
                 "## Decision and limits", "",
                 "**BLOCKED: no successful answer evidence.** Preserve the prompt plan; collect or import actual answers before making discovery claims." if not counts["success"] else "Use the traceable observations and analyst-reviewed findings below to select follow-up work. No aggregate visibility score or causal ranking claim is justified.", "",
                 f"Completed prompt/engine pairs: {counts['completed_pairs']}/{counts['planned_pairs']}. Imported attempts: {counts['attempted']}; successful {counts['success']}, partial {counts['partial']}, failed {counts['failed']}, no-answer {counts['no-answer']}. Repeats are separate draws, not extra planned pairs.",
                 f"Successful answers with no returned citations or ordinary links: {counts['success_without_citations']}. An uncited answer remains an answer; it supplies no source evidence.",
                 f"Recorded historical capture cost: ${counts['known_cost_usd']:.6f}; unknown for {counts['cost_unknown_records']} records. Offline imports incur no provider calls. Known client latency sum: {counts['known_elapsed_ms']} ms; unknown for {counts['latency_unknown_records']} records.", "",
                 "Requested country, provider-described surface and client timestamps are not verified capture geography, independently observed UI or provider capture time. Unknown model/session/personalization/search details remain unknown. Citations are candidate evidence, not proof of factual support or causation. Cross-engine/surface and repeat comparisons require matching conditions and explicit caveats.", "",
                 "Context integrity covers the three canonical files and available relative supporting files inside the supplied pack. Full supporting material was NOT snapshotted for source IDs: " + (", ".join(x['source_id'] for x in m.get('external_context_evidence', [])) or "none") + ". External/unavailable material must be supplied and inspected separately; frozen register excerpts do not establish full-source access.", "",
                 "## Buyer-question map", "", "| Prompt | Class / stage | Priority / rationale | Provenance | Exact question |", "|---|---|---|---|---|"]
        for p in prompts:
            lines.append("| " + " | ".join(cell(x) for x in (p["prompt_id"], p["prompt_class"] + " / " + p["stage"], p["priority"] + ": " + p["priority_rationale"], p["evidence_kind"] + " " + p["evidence_refs"], p["exact_prompt"])) + " |")
        lines += ["", "## Capture coverage", "", "| Engine | Stage | Class | Planned pairs | Attempts | Success | Partial | Failed | No answer | Reviewed success |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for g in counts["groups"]:
            lines.append("| " + " | ".join(cell(g[k]) for k in ("engine", "stage", "prompt_class", "planned_pairs", "attempted", "success", "partial", "failed", "no-answer", "reviewed_success")) + " |")
        lines += ["", "### Per-observation provenance", "", "| Observation | Prompt | Engine / surface | Status | Model | Requested / verified geography | Citations returned |", "|---|---|---|---|---|---|---|"]
        for o in observations:
            lines.append("| " + " | ".join(cell(x) for x in (o['observation_id'], o['prompt_id'], o['engine'] + ' / ' + o['surface'], o['status'], o.get('model') or 'unknown', (o.get('requested_geography') or 'unknown') + ' / ' + (o.get('capture_location') or 'unknown'), 'none' if o.get('no_citations') else 'yes; support unverified')) + " |")
        lines += ["", "### Target-owned link evidence", "", "Each count is binary per successful unbranded answer. Ordinary Markdown links, operator-declared displayed citations and provider-source candidates remain distinct; no source candidate is promoted to a displayed citation. Ownership here means matching the context's canonical domain/subdomain, not verified endorsement.", "", "| Engine | Stage | Successful denominator | Owned ordinary links | Owned manual displayed citations | Owned provider-source candidates |", "|---|---|---:|---:|---:|---:|"]
        for g in counts['groups']:
            if g['prompt_class'] == 'unbranded':
                lines.append("| " + " | ".join(cell(g[k]) for k in ('engine','stage','success','owned_ordinary_link_answers','owned_manual_displayed_citation_answers','owned_provider_source_candidate_answers')) + " |")
        lines += ["", "## Recorded brand findings", "", "Counts below are per successful eligible unbranded answer, deduplicated per brand. Branded probes, partial/failed answers, source-only names and ambiguous entities are excluded. Missing/unreviewed findings are not brand absence. Conditional recommendations are separate; a citation never establishes recommendation.", "", "| Engine | Stage | Brand | Mentions | Explicit recommendations | Conditional | Successful denominator |", "|---|---|---|---:|---:|---:|---:|"]
        for b in counts["brands"]:
            lines.append("| " + " | ".join(cell(b[k]) for k in ("engine", "stage", "brand", "mentions", "recommendations", "conditional", "denominator")) + " |")
        if not findings:
            lines += ["", "No analyst findings recorded; do not interpret this as target/competitor absence."]
        displayed_findings = findings[:config.get("report_finding_limit")] if config.get("report_finding_limit") else findings
        if config:
            research = read_json(run / "research/question-research.json")
            lines += ["", f"Execution mode: {config['mode']}. Question research status: {research['status']}. {cell(research['coverage_limitations'])}",
                      "Question-level provenance, observed language and demand limitations: `research/question-research.json`. Founder-facing one-page brief: `intelligence-brief.md` (printable HTML alongside).",
                      f"Showing {len(displayed_findings)}/{len(findings)} analytical records; complete exact excerpts and classifications remain in findings.csv. The original answers are never shortened."]
        for f in displayed_findings:
            excerpt = f['evidence_excerpt']
            limit = config.get("excerpt_char_limit")
            if limit and len(excerpt) > limit:
                excerpt = excerpt[:limit] + "… [display excerpt shortened; exact full quote in findings.csv]"
            lines += ["", f"- **{cell(f['finding_id'])}: {cell(f['brand'])}** ({cell(f['observation_ids'])}; prompts {cell(f['prompt_ids'])}; {cell(f['mention_scope'])}/{cell(f['entity_type'])}). {cell(f['interpretation'])} Evidence: “{cell(excerpt)}”. Claims: {cell(f['context_claim_ids']) or 'none'}; assessment: {cell(f['claim_assessment'])}. Uncertainty: {cell(f['uncertainty'])}."]
        lines += ["", "## Source inspection queue", "", "Up to eight recurring page candidates, grouped conservatively while original URLs/fragments remain in observations. Layer names distinguish ordinary answer links, image assets, provider metadata, operator-declared displayed citations and retrieved-only links. Select relevant cited pages for inspection; recurrence or retrieval does not prove support or causation.", "", "| Candidate page | Observation IDs | Returned layers | Row references |", "|---|---|---|---|"]
        for source in source_candidates(observations)[:5 if config.get('mode') == 'workshop' else 8]:
            lines.append("| " + " | ".join(cell(x) for x in (source['url'], ';'.join(sorted(source['observations'])), ';'.join(sorted(source['layers'])), ';'.join(sorted(source['refs'])))) + " |")
        lines += ["", "## Source evidence and prioritized opportunity hypotheses", "", "Only registered inspected/supplied snapshots support source findings. Uninspected/blocked candidates establish no page facts. Absence applies only to the inspected snapshot, not the whole site or web."]
        rank = {"high": 0, "medium": 1, "low": 2}
        opportunities = sorted((c for c in citations if c["opportunity_hypothesis"]), key=lambda c: (rank[c["priority"]], c["source_id"]))[:3]
        for c in opportunities:
            verified = c["access_status"] in {"accessed", "supplied"}
            lines += ["", f"### {cell(c['source_id'])} — {cell(c['priority'])} priority ({'inspected evidence; action remains a hypothesis' if verified else 'UNVERIFIED candidate; inspect first'})",
                      f"Hypothesis: {cell(c['opportunity_hypothesis'])}", f"Rationale: {cell(c['priority_rationale'])}",
                      f"Source: {cell(c['url'])}; type: {cell(c['source_type'])}; status: {c['access_status']}; evidence: {cell(c['evidence_ref']) or 'none'}; observations: {cell(c['observation_ids'])}; findings: {cell(c['finding_ids'])}; context claims: {cell(c['context_claim_ids']) or 'none'}.",
                      f"Inspected excerpt: {cell(c['evidence']) or 'Not inspected; no page evidence claimed.'}",
                      f"Next action: {cell(c['next_action'])}", f"Limitations: {cell(c['limitations'])}"]
        if len(opportunities) < 3:
            lines += ["", f"Only {len(opportunities)} supported or explicitly unverified opportunity hypotheses recorded; no filler opportunities generated."]
        lines += ["", "## Evidence, handoff and next gate", "", "Complete structured data: `buyer-prompts.csv`, `observations.jsonl`, `findings.csv`, `citation-opportunities.csv`, `run-manifest.json`. Raw files, normalized records and registered snapshots are hash-checked; prior report revisions remain under `reports/`. Analyst CSVs remain editable and are validated on each report.", "",
                  "Stable prompt/observation/finding/source/claim IDs support the existing Workflow 2 preparation and Workflow 3 coordination contracts; this W1 report does not authorize downstream execution or scheduling. Product claims are engine statements until separately verified. Source access does not prove a causal role. Provider terms/access and hosted artifact retention need operator review; do not redistribute live answers publicly.", "",
                  "Next gate: owner review of this actual scope, source-access limitations and evidence-linked priorities. Additional collection, publication and downstream execution need applicable authorization. This report alone does not establish founder approval, participant readiness or a tested conventional-chat runtime.", ""]
        brief = render_brief(m, prompts, observations, findings, citations, brief_data, contains_alias).encode() if config else None
        report = "\n".join(lines).encode()
        relative = f"reports/discovery-report-{len(m['reports']) + 1:03d}.md"
        write_new(run / relative, report, readonly=True)
        replace_file(run / "discovery-report.md", report)
        m["reports"].append({"path": relative, "sha256": digest(report), "created_at": now(),
                             "input_fingerprint": report_fingerprint(run, m),
                             "findings_sha256": digest((run / "findings.csv").read_bytes()),
                             "citations_sha256": digest((run / "citation-opportunities.csv").read_bytes())})
        if brief is not None:
            brief_ref = relative.replace("discovery-report-", "intelligence-brief-")
            html_ref = brief_ref.removesuffix(".md") + ".html"
            html_bytes = brief_html(brief.decode(), company=company_name((run / "context/company-profile.md").read_text(), m["company_id"])).encode()
            for path, data, current in ((brief_ref, brief, "intelligence-brief.md"), (html_ref, html_bytes, "intelligence-brief.html")):
                write_new(run / path, data, readonly=True)
                replace_file(run / current, data)
            m["reports"][-1].update({"brief_path": brief_ref, "brief_sha256": digest(brief), "brief_html_path": html_ref, "brief_html_sha256": digest(html_bytes)})
        replace_file(run / "run-manifest.json", json_bytes(m))
    return counts


def validate_run(run, *, require_current_report=False):
    try:
        m, context, prompts, observations = load_run(Path(run))
        findings, citations = checked_analysis(Path(run), m, context, prompts, observations)
        if "workflow_config" in m:
            validate_brief(read_json(Path(run) / "brief-input.json"), findings, citations, context["claims"])
        for record in m["reports"]:
            require(digest(local_file(Path(run), record["path"]).read_bytes()) == record["sha256"], "Archived report integrity mismatch")
            for field in ("brief", "brief_html"):
                if field + "_path" in record:
                    require(digest(local_file(Path(run), record[field + "_path"]).read_bytes()) == record[field + "_sha256"], "Archived brief integrity mismatch")
        if m["reports"]:
            require(digest((Path(run) / "discovery-report.md").read_bytes()) == m["reports"][-1]["sha256"], "Current report differs from archived latest report; regenerate it")
            if "workflow_config" in m:
                for field, name in (("brief", "intelligence-brief.md"), ("brief_html", "intelligence-brief.html")):
                    require(digest((Path(run) / name).read_bytes()) == m["reports"][-1][field + "_sha256"], "Current brief differs from archived report; regenerate it")
        if require_current_report:
            require(m["reports"] and m["reports"][-1].get("input_fingerprint") == report_fingerprint(Path(run), m), "Report is stale; run report before handoff")
            require(m.get("counts") == calculate_counts(m, prompts, observations, findings), "Manifest counts differ from validated observations/findings")
        require(set(m["reviewed_observations"]) <= {o["observation_id"] for o in observations}, "Unknown reviewed observation")
        return []
    except (ValueError, OSError, KeyError, TypeError, csv.Error) as exc:
        return [str(exc)]


def fork_run(args):
    old, _, _, _ = load_run(args.run)
    new_args = argparse.Namespace(context=args.run / "context", prompts=args.prompts or args.run / "buyer-prompts.csv",
                                  run=args.output, run_id=args.run_id, scope=old["scope"], exploratory=old["exploratory"],
                                  synthetic=old["synthetic"], engines=old["engines"], alias=old["aliases"])
    if "workflow_config" in old:
        new_args.mode = old["workflow_config"]["mode"]
        new_args.plan_note = getattr(args, "plan_note", None) or old["workflow_config"]["plan_note"]
        new_args.research = getattr(args, "research", None) or args.run / "research"
    # Identical wording keeps the same stable ID; changed wording must use a new ID.
    before = {p["prompt_id"]: p for p in read_csv(args.run / "buyer-prompts.csv", PROMPT_COLUMNS)}
    for p in read_csv(new_args.prompts, PROMPT_COLUMNS):
        require(p["prompt_id"] not in before or p == before[p["prompt_id"]], "Changed prompt metadata/text must receive a new prompt ID")
    output = init_run(new_args)
    m = read_json(output / "run-manifest.json")
    m["parent_run_id"] = old["run_id"]
    replace_file(output / "run-manifest.json", json_bytes(m))
    render_report(output)
    return output


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Freeze existing Module 00 context and reviewed prompt library outside Git")
    for name in ("context", "prompts", "run"):
        init.add_argument("--" + name, type=Path, required=True)
    init.add_argument("--run-id", required=True)
    init.add_argument("--scope", required=True)
    init.add_argument("--exploratory", action="store_true")
    init.add_argument("--synthetic", action="store_true")
    init.add_argument("--engines", nargs="+", default=["chatgpt", "gemini"])
    init.add_argument("--alias", action="append", default=[])
    init.add_argument("--mode", choices=["workshop", "comprehensive"], help="Add research provenance and concise brief; omission retains legacy 1.0 behavior")
    init.add_argument("--research", type=Path, help="Private directory containing question-research.json and its snapshots")
    init.add_argument("--plan-note", default="", help="Rationale for deviating from the selected mode's default sample")
    imp = sub.add_parser("import", help="Normalize one saved Treg/manual capture without network calls")
    imp.add_argument("--run", type=Path, required=True)
    imp.add_argument("--capture", type=Path, required=True)
    imp.add_argument("--prompt-id", required=True)
    imp.add_argument("--observation-id", required=True)
    imp.add_argument("--repeat-index", type=int, default=1)
    ev = sub.add_parser("evidence", help="Register an actually accessed or permitted supplied source snapshot")
    ev.add_argument("--run", type=Path, required=True)
    ev.add_argument("--file", type=Path, required=True)
    ev.add_argument("--evidence-id", required=True)
    ev.add_argument("--url", required=True)
    ev.add_argument("--publisher", required=True)
    ev.add_argument("--accessed-on", required=True)
    ev.add_argument("--access-status", choices=["accessed", "supplied"], required=True)
    for command in ("validate", "report", "review"):
        cmd = sub.add_parser(command)
        cmd.add_argument("--run", type=Path, required=True)
        if command == "review":
            cmd.add_argument("--observation-id", required=True, help="Explicit analyst review marker; not founder approval")
        if command == "validate":
            cmd.add_argument("--require-current-report", action="store_true", help="Handoff gate: require the report and counts to match all current inputs")
    fork = sub.add_parser("fork", help="New immutable run plan; unchanged prompts retain IDs")
    fork.add_argument("--run", type=Path, required=True)
    fork.add_argument("--output", type=Path, required=True)
    fork.add_argument("--run-id", required=True)
    fork.add_argument("--prompts", type=Path)
    fork.add_argument("--research", type=Path, help="Replacement research pack when changing question provenance")
    fork.add_argument("--plan-note", default="")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "init":
            print("Created private run:", init_run(args))
        elif args.command == "import":
            o = import_capture(args)
            print(f"Imported {o['observation_id']}: {o['status']}; offline, no API calls. Run report after analysis.")
        elif args.command == "evidence":
            add_evidence(args)
            print("Registered immutable evidence snapshot; factual interpretation requires review.")
        elif args.command == "validate":
            errors = validate_run(args.run, require_current_report=args.require_current_report)
            require(not errors, "; ".join(errors))
            print("PASS: run structure, frozen inputs, raw integrity and evidence references. Not factual certification.")
            m = read_json(args.run / "run-manifest.json")
            if not m["reports"] or m["reports"][-1].get("input_fingerprint") != report_fingerprint(args.run, m):
                print("WARNING: derived report is stale; run report and validate --require-current-report before handoff.")
        elif args.command == "report":
            print(json.dumps(render_report(args.run), ensure_ascii=False))
        elif args.command == "fork":
            print("Created new run:", fork_run(args))
        elif args.command == "review":
            with run_lock(args.run):
                m, c, p, observations = load_run(args.run)
                checked_analysis(args.run, m, c, p, observations)
                require(args.observation_id in {o["observation_id"] for o in observations}, "Unknown observation")
                if args.observation_id not in m["reviewed_observations"]:
                    m["reviewed_observations"].append(args.observation_id)
                replace_file(args.run / "run-manifest.json", json_bytes(m))
            print("Recorded analyst review; no claim of founder approval.")
    except (ValueError, OSError, KeyError, TypeError, csv.Error) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
