"""Optional, additive question-research contract. No network or provider calls."""
from datetime import datetime
import json
import math
from pathlib import Path
import re


KINDS = {"public-question", "customer-question", "ai-question-dataset",
         "search-keyword", "search-paa", "related-search", "search-result", "company-material"}
QUESTION_KINDS = {"public-question", "customer-question", "ai-question-dataset"}
WORDINGS = {"directly-observed", "constructed-from-evidence", "inferred"}
MODES = {
    "workshop": {"default_questions": 4, "unbranded": 3, "branded": 1,
                 "citation_page_target": [3, 5], "report_finding_limit": 20,
                 "excerpt_char_limit": 220, "execution_target_minutes": [5, 8]},
    "comprehensive": {"default_questions": 8, "unbranded": 6, "branded": 2,
                      "citation_page_target": [5, 8], "report_finding_limit": None,
                      "excerpt_char_limit": None, "execution_target_minutes": None},
}


def require(value, message):
    if not value:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def artifact(root, relative):
    require(text(relative) and not Path(relative).is_absolute(), "Research artifact needs a relative path")
    path = root / relative
    require(path.resolve().is_relative_to(root.resolve()) and not path.is_symlink(), "Research artifact escapes its pack")
    require(path.is_file(), "Missing research artifact: " + relative)
    return path


def validate_research(data, root, prompts, context):
    """Validate provenance, never certify a provider's methodology or factual truth."""
    require(isinstance(data, dict) and data.get("version") == "1.0", "Question research version must be 1.0")
    require(data.get("status") in {"completed", "limited", "blocked"}, "Research status required")
    require(text(data.get("coverage_limitations")), "Research coverage limitations required")
    require(isinstance(data.get("seeds"), list) and data["seeds"], "Research needs context-derived seeds")
    for seed in data["seeds"]:
        require(isinstance(seed, dict), "Each research seed must be an object")
        require(text(seed.get("topic")) and text(seed.get("rationale")), "Seed topic/rationale required")
        require(seed.get("context_claim_ids") and set(seed["context_claim_ids"]) <= set(context["claims"]), "Seed needs existing context claims")
    require(isinstance(data.get("attempts"), list) and data["attempts"], "Record actual research attempts, including access failures")
    for attempt in data["attempts"]:
        require(isinstance(attempt, dict), "Each research attempt must be an object")
        require(text(attempt.get("source")) and text(attempt.get("outcome")), "Research attempt source/outcome required")
        require(attempt.get("status") in {"accessed", "supplied", "blocked", "failed", "unavailable"}, "Invalid research attempt status")
        if attempt.get("artifact"):
            artifact(root, attempt["artifact"])
    signals = {}
    require(isinstance(data.get("signals"), list), "Research signals must be a list")
    for signal in data["signals"]:
        require(isinstance(signal, dict), "Each research signal must be an object")
        sid = signal.get("signal_id", "")
        require(re.fullmatch(r"Q[0-9]{3,}", sid) and sid not in signals, "Invalid/duplicate research signal ID")
        require(signal.get("kind") in KINDS, sid + ": invalid signal kind")
        for field in ("observed_text", "source", "locator", "retrieved_at", "limitations", "demand_limitations"):
            require(text(signal.get(field)), sid + ": missing " + field)
        stamp = datetime.fromisoformat(signal["retrieved_at"].replace("Z", "+00:00"))
        require(stamp.utcoffset() is not None, sid + ": retrieval time needs timezone")
        require(signal.get("access_status") in {"accessed", "supplied", "snippet"}, sid + ": signal needs actual returned evidence")
        snapshot = artifact(root, signal.get("artifact")).read_text(encoding="utf-8")
        try:
            contents = list(strings(json.loads(snapshot)))
        except json.JSONDecodeError:
            contents = [snapshot]
        require(any(signal["observed_text"] in s for s in contents), sid + ": observed text is absent from its snapshot")
        if signal["kind"] in QUESTION_KINDS:
            require(signal["access_status"] != "snippet" and text(signal.get("question_origin")), sid + ": actual question needs origin and full/supplied evidence, not a SERP snippet")
        if signal["kind"] == "ai-question-dataset":
            require(text(signal.get("collection_method")) and text(signal.get("dataset_scope")), sid + ": AI-question dataset needs verified collection method and corpus limits")
        require(isinstance(signal.get("demand_indicators"), list), sid + ": demand indicators must be a list; [] means unavailable")
        for indicator in signal["demand_indicators"]:
            require(isinstance(indicator, dict), sid + ": demand indicator must be an object")
            for field in ("metric", "unit", "geography", "period", "methodology", "limitations"):
                require(text(indicator.get(field)), sid + ": demand indicator needs " + field)
            value = indicator.get("value")
            require(value is None or (type(value) in (int, float) and math.isfinite(value) and value >= 0), sid + ": demand must be nonnegative or null, never fabricated zero")
            if value is not None:
                quote = indicator.get("evidence_excerpt", "")
                require(text(quote) and (quote in snapshot or any(quote in s for s in contents)), sid + ": numeric demand needs an exact source excerpt")
                numbers = re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?", quote.replace(",", ""))
                require(any(float(n) == value for n in numbers), sid + ": numeric demand differs from its excerpt")
            require(indicator.get("basis") in {"search-derived", "observed-corpus", "unknown"}, sid + ": identify demand basis")
            if indicator["basis"] == "observed-corpus":
                require(signal["kind"] in QUESTION_KINDS and text(signal.get("collection_method")), sid + ": observed demand needs documented collection method")
            if signal["kind"].startswith("search") or signal["kind"] == "related-search":
                require(indicator["basis"] != "observed-corpus", sid + ": search-derived signals are not observed conversations")
        signals[sid] = signal
    require(data["status"] != "completed" or signals, "Completed research cannot contain no signals")
    selections = data.get("selections")
    require(isinstance(selections, list), "Research selections must be a list")
    selected = {}
    for selection in selections:
        require(isinstance(selection, dict), "Each prompt selection must be an object")
        pid = selection.get("prompt_id")
        require(pid not in selected, "Duplicate prompt provenance")
        require(selection.get("wording") in WORDINGS, "Question wording provenance required")
        for field in ("commercial_relevance", "selection_rationale", "limitations"):
            require(text(selection.get(field)), str(pid) + ": missing " + field)
        ids = selection.get("signal_ids")
        require(isinstance(ids, list) and len(ids) == len(set(ids)) and set(ids) <= signals.keys(), str(pid) + ": invalid signal references")
        selected[pid] = selection
    require(set(selected) == {p["prompt_id"] for p in prompts}, "Every selected prompt needs exactly one provenance record")
    for prompt in prompts:
        row = selected[prompt["prompt_id"]]
        ids = row["signal_ids"]
        if row["wording"] == "inferred":
            require(prompt["evidence_kind"] == "inferred", "Strategic inference must remain inferred")
        else:
            require(ids and prompt["evidence_kind"] == "evidence-derived", "Researched wording needs signal evidence and evidence-derived classification")
            require(set(ids) <= set(prompt["evidence_refs"].split(";")), "Selected research IDs must appear in prompt evidence_refs")
        if row["wording"] == "directly-observed":
            require(any(signals[s]["kind"] in QUESTION_KINDS and signals[s]["observed_text"] == prompt["exact_prompt"] for s in ids), "Directly observed wording must exactly match an actual question, not a keyword or PAA")
    return signals


def configuration(mode, prompts, engines, plan_note=""):
    require(mode in MODES, "Unknown execution mode")
    defaults = MODES[mode]
    counts = {kind: sum(p["prompt_class"] == kind for p in prompts) for kind in ("unbranded", "branded")}
    custom = counts != {k: defaults[k] for k in counts} or len(prompts) != defaults["default_questions"]
    if mode == "workshop":
        custom = custom or set(engines) != {"chatgpt", "gemini"}
    require(not custom or text(plan_note), "Non-default mode sample needs --plan-note explaining the bounded override")
    return {"version": "1.0", "mode": mode, **defaults, "engines": engines,
            "actual_questions": len(prompts), "plan_note": plan_note,
            "analysis_scope": "commercially relevant findings; exhaustive entity classification is optional",
            "concurrency": {"default_max_in_flight": 1, "policy": "External collector may raise only within checked provider limits and reserved total budget; unknown limits stay explicit. No auto-retry."}}
