#!/usr/bin/env python3
"""Offline Workflow 2: freeze evidence, prepare assets, record version-bound decisions.
No browser, provider, publishing or execution connector is invoked.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, date
import report_presentation as presentation
import json
from pathlib import Path
import shutil
import sys
import tempfile

import discovery_intelligence as upstream
from discovery_intelligence import (require, read_json, json_bytes, digest, write_new,
    replace_file, private_destination, local_file, read_csv, csv_bytes, refs, identifier, now, run_lock)

VERSION = "1.0"
ACTION_COLUMNS = tuple("""action_id lane priority title commercial_objective rationale evidence_status
prompt_ids observation_ids finding_ids opportunity_ids context_claim_ids supplemental_evidence_ids
target_locator proposed_deliverable dependencies owner_role verification_plan preparation_status
artifact_ref limitations claim_mode supporting_artifact_refs decision_request submission_channel
eligibility_evidence_ids execution_status""".split())
EVIDENCE_COLUMNS = tuple("""evidence_id locator publisher accessed_on access_status snapshot_ref
sha256 evidence_excerpt limitations attribution""".split())
CLAIM_MODES = {"verified-copy", "conditional-copy", "evidence-generation", "investigation", "external-pitch"}
DECISIONS = {"approve": "approved", "revise": "revise", "defer": "deferred", "reject": "rejected"}


def files(root):
    """Reject links, including linked directories; snapshot bytes, never execute them."""
    result = {}
    require(root.is_dir() and not root.is_symlink(), "Missing or linked source directory")
    for p in sorted(root.rglob("*")):
        require(not p.is_symlink(), "Symlink in snapshot: " + str(p))
        if p.is_file():
            require(p.name != ".write.lock", "Source has active/interrupted writer")
            result[p.relative_to(root).as_posix()] = digest(p.read_bytes())
    return result


def check_hashes(root, hashes):
    for rel, expected in hashes.items():
        require(digest(local_file(root, rel).read_bytes()) == expected, "Integrity mismatch: " + rel)


def save_manifest(run, m):
    replace_file(run / "execution-manifest.json", json_bytes(m))


def source_data(run):
    errors = upstream.validate_run(run / "upstream", require_current_report=True)
    require(not errors, "Blocked upstream: " + "; ".join(errors))
    sm, context, prompts, observations = upstream.load_run(run / "upstream")
    findings, opportunities = upstream.checked_analysis(run / "upstream", sm, context, prompts, observations)
    return sm, context, prompts, observations, findings, opportunities


def evidence_rows(run, m):
    rows = read_csv(run / "evidence-register.csv", EVIDENCE_COLUMNS)
    require(digest((run / "evidence-register.csv").read_bytes()) == m["evidence_register_sha256"],
            "Evidence register changed outside evidence command")
    seen = set()
    for e in rows:
        identifier(e["evidence_id"], "X")
        require(e["evidence_id"] not in seen, "Duplicate supplemental evidence ID")
        seen.add(e["evidence_id"])
        require(e["locator"] and e["publisher"] and e["limitations"], "Evidence provenance/limitations required")
        require(e["access_status"] in {"accessed", "supplied", "blocked", "uninspected"}, "Invalid evidence access")
        if e["access_status"] in {"accessed", "supplied"}:
            date.fromisoformat(e["accessed_on"])
            require(e["snapshot_ref"].startswith("evidence/") and e["evidence_excerpt"].strip(), "Inspected evidence needs snapshot and excerpt")
            data = local_file(run, e["snapshot_ref"]).read_bytes()
            require(digest(data) == e["sha256"], "Supplemental snapshot changed")
            require(e["evidence_excerpt"] in data.decode("utf-8"), "Supplemental excerpt absent from snapshot")
            require(e["access_status"] != "supplied" or e["attribution"], "Supplied evidence needs attribution")
        else:
            require(not any(e[k] for k in ("accessed_on", "snapshot_ref", "sha256", "evidence_excerpt")),
                    "Blocked/uninspected evidence cannot claim page facts")
    return rows


def fingerprint(row, asset_hashes, evidence, dependencies):
    return digest(json_bytes({"action": row, "assets": asset_hashes, "evidence": evidence, "dependencies": dependencies}))


def action_rows(run, m, data, evidence):
    sm, context, prompts, observations, findings, opportunities = data
    rows = read_csv(run / "action-plan.csv", ACTION_COLUMNS)
    require(len(rows) <= m["max_actions"], "Action count exceeds configured maximum")
    ids = [r["action_id"] for r in rows]
    require(len(ids) == len(set(ids)), "Duplicate action ID")
    known = {
        "prompt_ids": {p["prompt_id"] for p in prompts},
        "observation_ids": {o["observation_id"] for o in observations},
        "finding_ids": {f["finding_id"] for f in findings},
        "opportunity_ids": {u["source_id"] for u in opportunities},
        "context_claim_ids": set(context["claims"]),
        "supplemental_evidence_ids": {e["evidence_id"] for e in evidence},
        "eligibility_evidence_ids": {e["evidence_id"] for e in evidence},
        "dependencies": set(ids),
    }
    obs = {o["observation_id"]: o for o in observations}
    fs = {f["finding_id"]: f for f in findings}
    us = {u["source_id"]: u for u in opportunities}
    es = {e["evidence_id"]: e for e in evidence}
    for a in rows:
        identifier(a["action_id"], "A")
        require(a["lane"] in {"A", "B", "C"} and a["priority"] in {"high", "medium", "low"}, "Invalid lane/priority")
        require(a["evidence_status"] in {"supported", "conditional", "unverified"}, "Invalid evidence status")
        require(a["preparation_status"] in {"draft", "ready_for_review", "blocked"}, "Invalid preparation status")
        require(a["claim_mode"] in CLAIM_MODES, "Invalid claim mode")
        require(a["execution_status"] == "not-executed", "Workflow 2 cannot record external execution")
        for key in ("title", "commercial_objective", "rationale", "target_locator", "proposed_deliverable",
                    "owner_role", "verification_plan", "limitations", "decision_request"):
            require(a[key], a["action_id"] + ": missing " + key)
        require(len(a["title"].split()) <= 14 and len(a["commercial_objective"].split()) <= 30
                and len(a["decision_request"].split()) <= 35, "Keep founder decision-card fields concise")
        for key, values in known.items():
            linked = refs(a[key])
            require(len(linked) == len(set(linked)) and set(linked) <= values, "Unknown/duplicate " + key)
        require(a["action_id"] not in refs(a["dependencies"]), "Action cannot depend on itself")
        require(a["finding_ids"] or a["opportunity_ids"] or a["context_claim_ids"], "Action needs upstream evidence")
        for oid in refs(a["observation_ids"]):
            require(obs[oid]["status"] in {"success", "partial"}, "Failed observations cannot substantiate actions")
            require(obs[oid]["prompt_id"] in refs(a["prompt_ids"]), "Observation/prompt mismatch")
        for fid in refs(a["finding_ids"]):
            require(set(refs(fs[fid]["observation_ids"])) <= set(refs(a["observation_ids"])), "Finding/observation mismatch")
            require(set(refs(fs[fid]["prompt_ids"])) <= set(refs(a["prompt_ids"])), "Finding/prompt mismatch")
        for uid in refs(a["opportunity_ids"]):
            require(set(refs(us[uid]["observation_ids"])) <= set(refs(a["observation_ids"])), "Opportunity/observation mismatch")
        inspected = [es[x] for x in refs(a["supplemental_evidence_ids"]) if es[x]["access_status"] in {"accessed", "supplied"}]
        inspected_upstream = [us[x] for x in refs(a["opportunity_ids"]) if us[x]["access_status"] in {"accessed", "supplied"}]
        if a["evidence_status"] == "supported":
            require(inspected or inspected_upstream, "Supported action needs inspected/supplied source evidence")
        if a["claim_mode"] in {"verified-copy", "external-pitch"}:
            require(a["evidence_status"] == "supported", "Verified copy/pitch requires supported evidence")
            inspected_locators = [e["locator"] for e in inspected] + [u["url"] for u in inspected_upstream]
            require(any(upstream.canonical_page(url) == upstream.canonical_page(a["target_locator"]) for url in inspected_locators),
                    "Verified copy/pitch needs the exact target page inspected")
            for cid in refs(a["context_claim_ids"]):
                c = context["claims"][cid]
                require(c["review"] not in {"unknown", "disputed"} and c["origin"] not in {"unknown", "inference"},
                        "Unsupported/conflicting context needs conditional copy or investigation")
        if a["claim_mode"] == "external-pitch":
            require(a["lane"] == "C" and a["submission_channel"].startswith(("https://", "http://")), "Pitch needs documented public submission channel")
            eligibility = refs(a["eligibility_evidence_ids"])
            require(eligibility and set(eligibility) <= set(refs(a["supplemental_evidence_ids"])), "Pitch needs linked eligibility evidence")
            require(any(es[x]["access_status"] in {"accessed", "supplied"} and a["submission_channel"] in es[x]["evidence_excerpt"] for x in eligibility),
                    "Pitch channel/eligibility must occur in inspected evidence")
        if a["preparation_status"] == "ready_for_review":
            require(a["artifact_ref"], "Ready action needs an actual work product")
        paths = ([a["artifact_ref"]] if a["artifact_ref"] else []) + refs(a["supporting_artifact_refs"])
        require(len(paths) == len(set(paths)), "Duplicate asset references")
        for rel in paths:
            require(rel.startswith("assets/"), "Assets must be under assets/")
            require(local_file(run, rel).is_file(), "Missing prepared asset")
        if a["artifact_ref"]:
            body = local_file(run, a["artifact_ref"]).read_text()
            require("Action: " + a["action_id"] in body, "Main asset needs Action: ID")
            for heading in ("## Work product", "## Evidence", "## Claims to verify", "## Acceptance checks"):
                require(heading in body, "Asset missing " + heading)
    def visit(aid, trail):
        require(aid not in trail, "Cyclic action dependency")
        for dep in refs(next(a for a in rows if a["action_id"] == aid)["dependencies"]):
            visit(dep, trail | {aid})
    for aid in ids:
        visit(aid, set())
    return rows


def current_fingerprints(run, rows, evidence):
    byid = {a["action_id"]: a for a in rows}
    es = {e["evidence_id"]: e for e in evidence}
    result = {}
    def one(aid):
        if aid in result:
            return result[aid]
        a = byid[aid]
        deps = {dep: one(dep)["fingerprint"] for dep in refs(a["dependencies"])}
        paths = ([a["artifact_ref"]] if a["artifact_ref"] else []) + refs(a["supporting_artifact_refs"])
        hashes = {rel: digest(local_file(run, rel).read_bytes()) for rel in paths}
        linked = [es[x] for x in sorted(set(refs(a["supplemental_evidence_ids"]) + refs(a["eligibility_evidence_ids"])))]
        result[aid] = {"fingerprint": fingerprint(a, hashes, linked, deps), "asset_hashes": hashes}
        return result[aid]
    for aid in byid:
        one(aid)
    return result


def history_and_decisions(run, m):
    history = {}
    for entry in m["history"]:
        data = local_file(run, entry["path"]).read_bytes()
        require(digest(data) == entry["sha256"], "Action history changed")
        record = json.loads(data)
        aid, revision = record["action"]["action_id"], record["revision"]
        require(revision == len(history.get(aid, [])) + 1, "Nonsequential action revisions")
        check_hashes(run, record["archived_asset_hashes"])
        history.setdefault(aid, []).append(record)
    raw = (run / "decisions.jsonl").read_bytes()
    require(digest(raw) == m["decisions_sha256"], "Decision log changed outside decision command")
    decisions = []
    previous = None
    for line in raw.decode().splitlines():
        d = json.loads(line)
        require(d["decision_id"] == f"D{len(decisions)+1:03d}", "Nonsequential decision ID")
        require(d["previous_hash"] == previous, "Decision history chain mismatch")
        require(d["decision"] in DECISIONS and d["reviewer"] and d["authority"] and d["notes"], "Decision/attribution required")
        require(d["scope"] == "asset-review-only", "Asset decision is not external authorization")
        require(datetime.fromisoformat(d["timestamp"]).utcoffset() is not None, "Decision timestamp needs timezone")
        require(d["reviewer_role"] in {"founder", "delegated-operator", "synthetic-reviewer"}, "Invalid reviewer role")
        require(d["reviewer_role"] != "synthetic-reviewer" or m["synthetic"], "Synthetic approval forbidden for real input")
        records = history.get(d["action_id"], [])
        require(0 < d["revision"] <= len(records), "Decision has unknown action revision")
        record = records[d["revision"]-1]
        require(record["fingerprint"] == d["fingerprint"], "Decision/action fingerprint mismatch")
        if d["decision"] == "approve":
            require(record["action"]["preparation_status"] == "ready_for_review", "Only prepared assets can be approved")
        previous = digest(json_bytes(d))
        decisions.append(d)
    return history, decisions


def load(run, *, current=False):
    run = private_destination(run)
    m = read_json(run / "execution-manifest.json")
    require(m["schema_version"] == VERSION, "Unsupported execution schema")
    require(m["source_ref"] == "upstream", "Missing portable source snapshot")
    require(m["mode"] in {"workshop", "comprehensive"}, "Invalid execution mode")
    require(type(m["max_actions"]) is int and m["max_actions"] > 0, "Invalid action limit")
    require(m["mode"] != "workshop" or m["max_actions"] <= 3, "Workshop maximum is three actions")
    require(m["budget_usd"] == m["actual_cost_usd"] == 0, "Workflow 2 has zero budget/cost")
    require(files(run / "upstream") == m["source_input_hashes"], "Upstream snapshot changed or incomplete")
    data = source_data(run)
    sm = data[0]
    for k, v in (("company_id", sm["company_id"]), ("source_workflow_1_run_id", sm["run_id"]),
                 ("source_profile_version", sm["profile_version"]), ("synthetic", sm["synthetic"]),
                 ("exploratory", sm["exploratory"])):
        require(m[k] == v, "Source identity/version/flags changed: " + k)
    evidence = evidence_rows(run, m)
    history, decisions = history_and_decisions(run, m)
    rows = action_rows(run, m, data, evidence)
    require(set(history) <= {a["action_id"] for a in rows}, "Do not remove historical actions; block or reject them")
    usable = any(o["status"] == "success" and o["observation_id"] in sm["reviewed_observations"] for o in data[3])
    require(usable or not rows, "No reviewed successful upstream observations; actions blocked")
    fingerprints = current_fingerprints(run, rows, evidence)
    if current:
        require(set(m["outputs"]) == {"execution-brief.md", "execution-brief.html"}, "Missing required report output references")
        require(m["prepared_input_hash"] == digest(csv_bytes(ACTION_COLUMNS, rows)), "Action plan changed; run prepare")
        for aid, entry in fingerprints.items():
            require(aid in history and history[aid][-1]["fingerprint"] == entry["fingerprint"], "Asset/action changed; run prepare to reset decision")
        require(m["report_input_hash"] == report_input(run, m), "Execution brief is stale; run report")
        check_hashes(run, m["outputs"])
        states, status, errors = derived_state(rows, history, decisions, fingerprints, usable)
        require(m["actions"] == states and m["stage_status"] == status and m["errors"] == errors,
                "Manifest state differs from action/decision evidence")
    return m, data, evidence, history, decisions, rows, fingerprints, usable


def report_input(run, m):
    return digest(json_bytes({"plan": digest((run / "action-plan.csv").read_bytes()),
        "evidence": m["evidence_register_sha256"], "decisions": m["decisions_sha256"],
        "history": m["history"], "source": m["source_input_hashes"], "scope": m["scope"],
        "mode": m["mode"], "max_actions": m["max_actions"]}))


def init(args):
    run = private_destination(args.run)
    identifier(args.run_id)
    require(args.scope.strip() and not run.exists(), "Scope required; run destination must be new")
    require(not run.is_relative_to(args.source.resolve()), "Destination cannot be inside source")
    require(args.max_actions > 0 and (args.mode != "workshop" or args.max_actions <= 3), "Workshop maximum is three")
    hashes = files(args.source)
    run.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".execution-init-", dir=run.parent))
    try:
        for rel in hashes:
            write_new(temp / "upstream" / rel, local_file(args.source, rel).read_bytes(), readonly=True)
        data = source_data(temp)
        sm = data[0]
        for name, content in (("action-plan.csv", csv_bytes(ACTION_COLUMNS)),
                              ("evidence-register.csv", csv_bytes(EVIDENCE_COLUMNS)), ("decisions.jsonl", b"")):
            write_new(temp / name, content)
        m = {"schema_version": VERSION, "run_id": args.run_id, "company_id": sm["company_id"],
             "source_workflow_1_run_id": sm["run_id"], "source_profile_version": sm["profile_version"],
             "source_ref": "upstream", "source_input_hashes": hashes, "mode": args.mode,
             "max_actions": args.max_actions, "scope": args.scope, "synthetic": sm["synthetic"],
             "exploratory": sm["exploratory"], "created_at": now(), "updated_at": now(), "revision": 0,
             "stage_status": "triage", "budget_usd": 0, "actual_cost_usd": 0, "errors": [],
             "evidence_register_sha256": digest(csv_bytes(EVIDENCE_COLUMNS)),
             "decisions_sha256": digest(b""), "history": [], "actions": {}, "outputs": {},
             "prepared_input_hash": digest(csv_bytes(ACTION_COLUMNS)), "report_input_hash": None}
        write_new(temp / "execution-manifest.json", json_bytes(m))
        for name in ("assets", "evidence", "history"):
            (temp / name).mkdir()
        temp.rename(run)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    report(run)
    return {"run": str(run), "status": read_json(run / "execution-manifest.json")["stage_status"]}


def register_evidence(args):
    run = private_destination(args.run)
    with run_lock(run):
        m, _, evidence, *_ = load(run)
        record = read_json(args.record)
        require(set(record) == set(EVIDENCE_COLUMNS), "Evidence record must use exact documented fields")
        require(all(isinstance(v, str) for v in record.values()), "Evidence fields must be strings")
        identifier(record["evidence_id"], "X")
        require(record["evidence_id"] not in {e["evidence_id"] for e in evidence}, "Evidence IDs are immutable")
        require(not record["snapshot_ref"] and not record["sha256"], "Snapshot path/hash are CLI-managed")
        if args.file:
            require(record["access_status"] in {"accessed", "supplied"}, "Blocked sources cannot register a snapshot")
            content = args.file.read_bytes()
            require(record["evidence_excerpt"] and record["evidence_excerpt"] in content.decode("utf-8"), "Excerpt missing from snapshot")
            record["snapshot_ref"] = "evidence/" + record["evidence_id"] + ".txt"
            record["sha256"] = digest(content)
        else:
            require(record["access_status"] in {"blocked", "uninspected"}, "Inspected evidence needs --file")
        # Validate before committing; rollback the register and candidate snapshot on validation failure.
        old = (run / "evidence-register.csv").read_bytes()
        new = csv_bytes(EVIDENCE_COLUMNS, [*evidence, record])
        if args.file:
            write_new(run / record["snapshot_ref"], content, readonly=True)
        replace_file(run / "evidence-register.csv", new)
        candidate = {**m, "evidence_register_sha256": digest(new)}
        try:
            evidence_rows(run, candidate)
        except Exception:
            replace_file(run / "evidence-register.csv", old)
            if args.file:
                local_file(run, record["snapshot_ref"]).unlink()
            raise
        m.update(evidence_register_sha256=digest(new), updated_at=now())
        save_manifest(run, m)
    return {"registered": record["evidence_id"], "next": "prepare/report before handoff"}


def prepare(run):
    run = private_destination(run)
    with run_lock(run):
        m, _, evidence, history, _, rows, fingerprints, _ = load(run)
        for a in rows:
            aid = a["action_id"]
            current = fingerprints[aid]
            if aid in history and history[aid][-1]["fingerprint"] == current["fingerprint"]:
                continue
            revision = len(history.get(aid, [])) + 1
            folder = f"history/{aid}-r{revision:03d}"
            archived = {}
            for rel, sha in current["asset_hashes"].items():
                dest = folder + "/" + rel
                write_new(run / dest, local_file(run, rel).read_bytes(), readonly=True)
                archived[dest] = sha
            record = {"revision": revision, "prepared_at": now(), "action": a, **current,
                      "archived_asset_hashes": archived}
            path = folder + "/action.json"
            content = json_bytes(record)
            write_new(run / path, content, readonly=True)
            m["history"].append({"path": path, "sha256": digest(content)})
        m.update(revision=m["revision"]+1, updated_at=now(), prepared_input_hash=digest(csv_bytes(ACTION_COLUMNS, rows)))
        save_manifest(run, m)
    report(run)
    return {"prepared": len(rows), "revision": m["revision"]}


def decide(args):
    run = private_destination(args.run)
    with run_lock(run):
        m, _, _, history, decisions, rows, fingerprints, _ = load(run, current=True)
        require(args.action in history, "Unknown action")
        record = history[args.action][-1]
        require(record["revision"] == args.revision and record["fingerprint"] == args.fingerprint, "Decision must identify the current exact revision and fingerprint")
        require(args.role != "synthetic-reviewer" or m["synthetic"], "No synthetic approvals for real input")
        require(args.decision != "approve" or record["action"]["preparation_status"] == "ready_for_review", "Blocked/draft action cannot be approved")
        require(args.reviewer.strip() and args.authority.strip() and args.notes.strip(), "Actual reviewer, authority and notes required")
        d = {"decision_id": f"D{len(decisions)+1:03d}", "action_id": args.action,
             "revision": args.revision, "fingerprint": args.fingerprint, "timestamp": now(),
             "reviewer": args.reviewer, "reviewer_role": args.role, "decision": args.decision,
             "scope": "asset-review-only", "authority": args.authority, "notes": args.notes,
             "previous_hash": digest(json_bytes(decisions[-1])) if decisions else None}
        with (run / "decisions.jsonl").open("ab") as f:
            f.write(json.dumps(d, ensure_ascii=False, allow_nan=False).encode()+b"\n")
        m.update(decisions_sha256=digest((run / "decisions.jsonl").read_bytes()), updated_at=now())
        save_manifest(run, m)
    report(run)
    return {"decision": d["decision_id"], "external_execution": "not-executed"}


def derived_state(rows, history, decisions, fingerprints, usable):
    states = {}
    for a in rows:
        aid = a["action_id"]
        require(aid in history and history[aid][-1]["fingerprint"] == fingerprints[aid]["fingerprint"], "Run prepare after editing assets")
        record = history[aid][-1]
        matching = [d for d in decisions if d["action_id"] == aid and d["revision"] == record["revision"] and d["fingerprint"] == record["fingerprint"]]
        state = DECISIONS[matching[-1]["decision"]] if matching else ("blocked" if a["preparation_status"] == "blocked" else "awaiting-decision")
        states[aid] = {"revision": record["revision"], **fingerprints[aid], "decision_state": state,
                       "execution_status": "not-executed", "dependency_ids": refs(a["dependencies"]),
                       "verification_plan": a["verification_plan"]}
    errors = [] if usable else ["No reviewed successful upstream observations; no usable execution input."]
    status = "blocked" if not usable or (rows and all(a["preparation_status"] == "blocked" for a in rows)) else ("awaiting-decisions" if rows else "triage")
    return states, status, errors


def report(run):
    run = private_destination(run)
    with run_lock(run):
        m, _, _, history, decisions, rows, fingerprints, usable = load(run)
        require(m["prepared_input_hash"] == digest(csv_bytes(ACTION_COLUMNS, rows)), "Run prepare after editing actions")
        states, status, errors = derived_state(rows, history, decisions, fingerprints, usable)
        lines = [f"# {m['company_id']} — execution brief", "", f"{m['mode'].capitalize()} · source {m['source_workflow_1_run_id']} · profile v{m['source_profile_version']}", "",
                 "Prepared for founder review. No external changes, publication or outreach have occurred.", ""]
        if not rows:
            lines += ["**BLOCKED: no usable source observations.**" if not usable else "No actions selected yet; no eligible opportunity or prepared asset is implied.", ""]
        for a in sorted(rows, key=lambda a: ({"high":0,"medium":1,"low":2}[a["priority"]], a["action_id"]))[:3]:
            state = states[a["action_id"]]
            lines += [f"## {a['action_id']}: {a['title']}", "",
                      f"Why: {a['commercial_objective']}",
                      f"Prepared: {a['artifact_ref'] or 'verification task only'}; {a['preparation_status']} / {a['evidence_status']}.",
                      "Evidence: " + ", ".join(filter(None, (a['finding_ids'], a['opportunity_ids'], a['context_claim_ids'], a['supplemental_evidence_ids']))) + ".",
                      f"Decision needed: {a['decision_request']}",
                      f"Next check: {a['verification_plan']}",
                      f"Revision {state['revision']}; {state['decision_state']}; execution not-executed.", ""]
        lines += ["## Review boundary", "",
                  f"{len(rows)} action(s); full rationale, evidence, dependencies and acceptance checks are in action-plan.csv and the linked assets. A changed action, asset or dependency requires a new prepared revision and new approval.",
                  "Approving a draft records a version-specific review decision only. A future external operation needs explicit authorization and a suitable executor. This prepared report does not authorize external execution.",
                  "Draft company context stays draft; engine statements and blocked pages are not verified facts. Hypothetical tests are not benchmark results. Unsupported claims remain verification work.",
                  "All source evidence, prepared revisions and decisions remain in this private portable directory. No visibility or commercial outcome is guaranteed.", ""]
        md = "\n".join(lines)
        require(len(md.split()) <= 550, "Execution brief exceeds 550 words; shorten decision fields")
        page = presentation.render_markdown(md, kind='execution',
            company=presentation.company_name((run/'upstream/context/company-profile.md').read_text(), m['company_id']))
        outputs = {"execution-brief.md": md.encode(), "execution-brief.html": page.encode()}
        for rel, content in outputs.items():
            replace_file(run / rel, content) if (run / rel).exists() else write_new(run / rel, content)
        m.update(actions=states, stage_status=status, errors=errors, updated_at=now(),
                 outputs={rel:digest(content) for rel,content in outputs.items()})
        m["report_input_hash"] = report_input(run, m)
        save_manifest(run, m)
    return {"stage_status": status, "actions": states, "errors": errors}


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command", required=True)
    i=sub.add_parser("init")
    i.add_argument("--source", type=Path, required=True)
    i.add_argument("--run", type=Path, required=True)
    i.add_argument("--run-id", required=True)
    i.add_argument("--scope", required=True)
    i.add_argument("--mode", choices=["workshop","comprehensive"], default="workshop")
    i.add_argument("--max-actions", type=int, default=3)
    e=sub.add_parser("evidence")
    e.add_argument("--run",type=Path,required=True)
    e.add_argument("--record",type=Path,required=True)
    e.add_argument("--file",type=Path)
    for name in ("prepare","report","validate"):
        c=sub.add_parser(name);c.add_argument("--run",type=Path,required=True)
    d=sub.add_parser("decide")
    d.add_argument("--run",type=Path,required=True)
    d.add_argument("--action",required=True)
    d.add_argument("--revision",type=int,required=True)
    d.add_argument("--fingerprint",required=True)
    d.add_argument("--decision",choices=DECISIONS,required=True)
    d.add_argument("--reviewer",required=True)
    d.add_argument("--role",choices=["founder","delegated-operator","synthetic-reviewer"],required=True)
    d.add_argument("--authority",required=True,help="Actual decision instruction/reference; never infer from silence")
    d.add_argument("--notes",required=True)
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.command=="init": result=init(args)
        elif args.command=="evidence": result=register_evidence(args)
        elif args.command=="prepare": result=prepare(args.run)
        elif args.command=="decide": result=decide(args)
        elif args.command=="report": result=report(args.run)
        else:
            m,*_=load(args.run,current=True)
            result={"validation":"PASS","stage_status":m["stage_status"],"note":"Integrity/reference checks, not factual certification or external permission."}
        print(json.dumps(result,ensure_ascii=False))
        return 0
    except (ValueError,OSError,KeyError,TypeError,csv.Error) as exc:
        print(json.dumps({"status":"blocked","error":str(exc),"external_execution":"not-executed"}),file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
