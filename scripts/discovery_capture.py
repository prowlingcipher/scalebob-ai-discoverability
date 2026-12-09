"""Offline, loss-preserving normalization of saved discovery captures.

No network, model calls, shell execution, or filesystem writes occur here.
Supported inputs are the saved Treg capture wrapper (request, response, optional
client timestamps/elapsed_ms), a direct MCP envelope with the same request and
client metadata alongside it, and the explicit ``manual-v1`` import format.
The caller must retain the original bytes and attach a hash/artifact reference.
Provider extraction is evidence to inspect, never a verified recommendation.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import html
import json
import math
import re
from urllib.parse import unquote_plus, urlsplit, urlunsplit


ENDPOINTS = {
    "cloro.ai-search.chatgpt.scrape": "chatgpt",
    "cloro.ai-search.gemini.scrape": "gemini",
}
STATUSES = {"success", "partial", "failed", "no-answer"}
TRACKING_KEYS = {"gclid", "dclid", "fbclid", "msclkid", "mc_cid", "mc_eid"}


def _string(value, field, *, required=False):
    if value is None and not required:
        return None
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(f"{field} must be {'a nonempty' if required else 'a'} string")
    return value


def _timestamp(value, field, *, required=False):
    value = _string(value, field, required=required)
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO timestamp with timezone") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return value


def _number(value, field):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{field} must be a finite nonnegative number or null")
    return value


def _url(value, field):
    _string(value, field, required=True)
    try:
        parts = urlsplit(value)
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
            raise ValueError
        if any(char.isspace() for char in value) or parts.username or parts.password:
            raise ValueError
        parts.port
    except ValueError as exc:
        raise ValueError(f"{field} must be an HTTP(S) URL without credentials or whitespace") from exc
    return parts


def canonical_page(url: str) -> str:
    """Inspection key only: remove fragments and known tracking parameters.

    Original URLs must also be retained. Non-tracking query bytes and their
    ordering are preserved; this does not assume all query parameters are noise.
    """
    parts = _url(url, "url")
    query = []
    for item in parts.query.split("&") if parts.query else []:
        key = unquote_plus(item.split("=", 1)[0]).casefold()
        if not key.startswith("utm_") and key not in TRACKING_KEYS:
            query.append(item)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path,
                       "&".join(query), ""))


def _unescape(value):
    return html.unescape(re.sub(r"\\([!\"#$%&'()*+,\-./:;<=>?@\[\]\\^_`{|}~])", r"\1", value))


def _destination(content):
    content = content.strip()
    if content.startswith("<"):
        end = content.find(">")
        return content[1:end] if end >= 0 else None
    depth, escaped, end = 0, False, 0
    for end, char in enumerate(content):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char.isspace() and depth == 0:
            return content[:end]
    return content if content else None


def _closing(text, start, opening, closing):
    depth, escaped = 1, False
    for i in range(start + 1, len(text)):
        char = text[i]
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return i
    return None


def _escaped(text, position):
    count = 0
    while position > 0 and text[position - 1] == "\\":
        count += 1
        position -= 1
    return count % 2 == 1


def markdown_links(markdown: str) -> tuple[list[dict], list[dict]]:
    """Extract ordinary/image links separately, retaining source offsets.

    Handles inline URLs with balanced parentheses, angle destinations and
    reference-style links. Code spans/fences and reference definitions are not
    answer links. It is a bounded Markdown extractor, not a browser renderer.
    """
    if not isinstance(markdown, str):
        raise ValueError("markdown must be a string")
    definitions, masked, fence = {}, [], None
    for line in markdown.splitlines(keepends=True):
        marker = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if marker:
            current = marker.group(1)
            if fence is None:
                fence = current
            elif current[0] == fence[0] and len(current) >= len(fence):
                fence = None
            masked.append(" " * len(line))
        elif fence is not None:
            masked.append(" " * len(line))
        else:
            definition = re.match(r"^\s{0,3}\[([^\]]+)\]:\s*(.+?)\s*$", line)
            if definition:
                key = " ".join(definition.group(1).casefold().split())
                definitions.setdefault(key, _destination(definition.group(2)))
                masked.append(" " * len(line))
            else:
                masked.append(line)
    text = "".join(masked)
    text = re.sub(r"(`+)(.*?)\1", lambda m: " " * len(m.group(0)), text)
    ordinary, images, i = [], [], 0
    while i < len(text):
        if text[i] != "[" or _escaped(text, i):
            i += 1
            continue
        image = i > 0 and text[i - 1] == "!" and not _escaped(text, i - 1)
        end = _closing(text, i, "[", "]")
        if end is None:
            i += 1
            continue
        label, destination, syntax, final = text[i + 1:end], None, None, end + 1
        if final < len(text) and text[final] == "(":
            close = _closing(text, final, "(", ")")
            if close is not None:
                destination = _destination(text[final + 1:close])
                syntax, final = "inline", close + 1
        elif final < len(text) and text[final] == "[":
            close = _closing(text, final, "[", "]")
            if close is not None:
                reference = text[final + 1:close] or label
                destination = definitions.get(" ".join(reference.casefold().split()))
                syntax, final = "reference", close + 1
        else:
            destination = definitions.get(" ".join(label.casefold().split()))
            syntax = "reference"
        if destination:
            url = _unescape(destination)
            try:
                _url(url, "Markdown destination")
            except ValueError:
                pass  # Local/unsafe schemes are preserved in Markdown, never followed.
            else:
                record = {"label": _unescape(label), "url": url,
                          "raw_destination": destination,
                          "markdown_start": i - 1 if image else i,
                          "markdown_end": final, "syntax": syntax}
                (images if image else ordinary).append(record)
        # A clickable image is both an ordinary destination and a separate
        # image asset. Revisit its label so reference definitions still apply.
        i = i + 1 if not image and "![" in label else max(final, i + 1)
    occupied = [(row["markdown_start"], row["markdown_end"]) for row in ordinary + images]
    for match in re.finditer(r"<(https?://[^<>\s]+)>", text):
        if any(start <= match.start() < end for start, end in occupied):
            continue
        url = _unescape(match.group(1))
        try:
            _url(url, "Markdown autolink")
        except ValueError:
            continue
        ordinary.append({"label": url, "url": url, "raw_destination": match.group(1),
                         "markdown_start": match.start(), "markdown_end": match.end(),
                         "syntax": "autolink"})
    ordinary.sort(key=lambda row: row["markdown_start"])
    images.sort(key=lambda row: row["markdown_start"])
    return ordinary, images


def _rows(value, field, observation_id, prefix, *, allow_none=False):
    if value is None and allow_none:
        return None
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{field} must be an array of objects")
    rows = []
    for i, source in enumerate(value, 1):
        row = deepcopy(source)
        if row.get("url") is not None:
            _url(row["url"], f"{field}[{i}].url")
        # Keep upstream names intact, even if a future provider emits row_id.
        if "row_id" in row:
            row["provider_row_id"] = row["row_id"]
        row["row_id"] = f"{observation_id}:{prefix}{i:03d}"
        rows.append(row)
    return rows


def _base(observation_id, prompt_id, exact_prompt, repeat_index):
    for value, field in [(observation_id, "observation_id"), (prompt_id, "prompt_id")]:
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value):
            raise ValueError(f"{field} must be a stable identifier without paths or separators")
    _string(exact_prompt, "exact_prompt", required=True)
    if isinstance(repeat_index, bool) or not isinstance(repeat_index, int) or repeat_index < 1:
        raise ValueError("repeat_index must be a positive integer")
    return {"observation_id": observation_id, "prompt_id": prompt_id,
            "exact_prompt": exact_prompt, "repeat_index": repeat_index,
            "target_market": None, "turn": 1, "provider_captured_at": None,
            "captured_at": None, "capture_location": None, "model": None,
            "language": None, "session_id": None, "personalization": None,
            "search_mode": None, "requested_search_mode": None,
            "requested_geography": None, "retrieved_links": None,
            "displayed_citations": [], "provider_sources": [],
            "citation_pills": [], "markdown_links": [], "image_links": [],
            "provider_entities": None, "follow_up_form": None,
            "hosted_html_url": None, "gateway_call_id": None,
            "elapsed_ms": None, "cost_usd": None, "error": None}


def _add_links(result):
    ordinary, images = markdown_links(result["markdown"])
    oid = result["observation_id"]
    result["markdown_links"] = _rows(ordinary, "markdown links", oid, "L")
    result["image_links"] = _rows(images, "image links", oid, "I")
    result["no_citations"] = not any(result[key] for key in
                                      ("displayed_citations", "provider_sources",
                                       "citation_pills", "markdown_links"))
    return result


def _manual(data, result):
    for field in ("exact_prompt", "engine", "surface"):
        _string(data.get(field), field, required=True)
    if data["exact_prompt"] != result["exact_prompt"]:
        raise ValueError("manual exact_prompt differs from the frozen prompt")
    status = data.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        raise ValueError("manual status must be success, partial, failed, or no-answer")
    text = _string(data.get("text", ""), "text")
    markdown = _string(data.get("markdown", ""), "markdown")
    if text is None or markdown is None:
        raise ValueError("manual text and markdown must be strings, not null")
    has_answer = bool(text.strip() or markdown.strip())
    if status in {"success", "partial"} and not has_answer:
        raise ValueError("success/partial manual captures require answer text or Markdown")
    if status == "no-answer" and has_answer:
        raise ValueError("no-answer manual captures cannot contain an answer")
    result.update({"capture_mode": "manual-import", "status": status,
                   "engine": data["engine"].strip().casefold(),
                   "surface": data["surface"], "surface_provenance": "operator-declared",
                   "provider": "manual", "endpoint_id": None,
                   "captured_at": _timestamp(data.get("captured_at"), "captured_at", required=True),
                   "capture_time_provenance": "operator-declared capture time",
                   "capture_location": _string(data.get("verified_capture_location"), "verified_capture_location"),
                   "location_provenance": "operator-declared; not independently verified",
                   "raw_answer": text, "markdown": markdown,
                   "model": _string(data.get("model"), "model"),
                   "language": _string(data.get("language"), "language"),
                   "requested_geography": _string(data.get("requested_geography"), "requested_geography"),
                   "session_mode": _string(data.get("session_mode"), "session_mode"),
                   "session_id": _string(data.get("session_id"), "session_id"),
                   "search_mode": _string(data.get("search_mode"), "search_mode"),
                   "personalization": _string(data.get("personalization"), "personalization"),
                   "error": deepcopy(data.get("error")),
                   "elapsed_ms": _number(data.get("elapsed_ms"), "elapsed_ms"),
                   "cost_usd": _number(data.get("cost_usd"), "cost_usd"),
                   "limitations": deepcopy(data.get("limitations", "Not supplied by operator")),
                   "displayed_citations_provenance": "operator-declared displayed citations; pages uninspected",
                   "displayed_citations": _rows(data.get("displayed_citations", []), "displayed_citations", result["observation_id"], "D"),
                   "retrieved_links": _rows(data.get("retrieved_links"), "retrieved_links", result["observation_id"], "R", allow_none=True)})
    if result["limitations"] is not None and not isinstance(result["limitations"], (str, list)):
        raise ValueError("limitations must be text or an array of strings")
    if isinstance(result["limitations"], list) and any(not isinstance(x, str) for x in result["limitations"]):
        raise ValueError("limitations array must contain strings")
    return _add_links(result)


def _treg_envelope(data):
    response = data.get("response", data)
    if response is None:
        if not data.get("error"):
            raise ValueError("missing Treg response and transport error")
        return {}
    if not isinstance(response, dict):
        raise ValueError("Treg response must be an object")
    mcp_error = response.get("isError")
    if mcp_error is not None and not isinstance(mcp_error, bool):
        raise ValueError("MCP isError must be boolean or null")
    def with_flag(value):
        output = deepcopy(value)
        output["_mcp_is_error"] = mcp_error
        return output
    structured = response.get("structuredContent")
    if structured is not None and not isinstance(structured, dict):
        raise ValueError("structuredContent must be an object")
    content = response.get("content", [])
    if not isinstance(content, list):
        raise ValueError("MCP content must be an array")
    parsed = []
    for item in content:
        if not isinstance(item, dict):
            raise ValueError("MCP content entries must be objects")
        if item.get("type") == "text" and isinstance(item.get("text"), str):
            try:
                obj = json.loads(item["text"])
            except (ValueError, TypeError):
                continue
            if isinstance(obj, dict):
                parsed.append(obj)
    if structured is not None:
        for obj in parsed:
            for key in ("body", "endpoint_id", "call_id", "status", "cost_usd", "error"):
                if key in structured and key in obj and structured[key] != obj[key]:
                    raise ValueError(f"MCP text and structuredContent disagree on {key}")
        return with_flag(structured)
    if len(parsed) == 1:
        return with_flag(parsed[0])
    if "body" in response or "endpoint_id" in response:
        return with_flag(response)
    if response.get("isError") is True:
        return with_flag({"error": deepcopy(content)})
    raise ValueError("Treg envelope has no unambiguous structured response")


def _treg(data, result):
    request = data.get("request")
    if not isinstance(request, dict):
        raise ValueError("Treg imports require the original request object")
    endpoint = request.get("endpoint_id")
    if not isinstance(endpoint, str) or endpoint not in ENDPOINTS:
        raise ValueError("unsupported endpoint; only the two fixed Cloro endpoints are accepted")
    params = request.get("body", request.get("params"))
    if not isinstance(params, dict):
        raise ValueError("Treg request params/body must be an object")
    if params.get("prompt") != result["exact_prompt"]:
        raise ValueError("Treg request prompt differs from the frozen prompt")
    envelope = _treg_envelope(data)
    if envelope.get("endpoint_id") not in (None, endpoint):
        raise ValueError("Treg response endpoint differs from the requested fixed endpoint")
    metadata = data.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("capture metadata must be an object")
    metadata = dict(metadata)
    for key in ("started_at", "finished_at", "elapsed_ms"):
        if key in data:
            if key in metadata and metadata[key] != data[key]:
                raise ValueError(f"conflicting capture metadata for {key}")
            metadata[key] = data[key]
    start = _timestamp(metadata.get("started_at"), "started_at")
    finish = _timestamp(metadata.get("finished_at"), "finished_at")
    if start and finish and datetime.fromisoformat(finish.replace("Z", "+00:00")) < datetime.fromisoformat(start.replace("Z", "+00:00")):
        raise ValueError("finished_at precedes started_at")
    http_status = envelope.get("status")
    if http_status is not None and (isinstance(http_status, bool) or not isinstance(http_status, int) or not 100 <= http_status <= 599):
        raise ValueError("Treg status must be an integer HTTP status or null")
    error = envelope.get("error") or data.get("error")
    if not error and envelope.get("_mcp_is_error") is True:
        error = "MCP tool reported an error"
    explicit_failure = bool(error or (http_status is not None and http_status >= 400))
    provider_error_body = None
    has_error_body = False
    body = envelope.get("body")
    if body is None:
        body = {}
    if not isinstance(body, dict):
        if not explicit_failure:
            raise ValueError("Treg body must be an object or null on an apparent success")
        # Providers can relay text/HTML or another JSON value on failure. Keep
        # it as error evidence, never as an answer or renderable HTML artifact.
        provider_error_body, has_error_body = deepcopy(body), True
        body = {}
    for flag in ("success", "partial"):
        if flag in body and body[flag] is not None and not isinstance(body[flag], bool):
            raise ValueError(f"provider {flag} must be boolean or null")
    error = error or body.get("error")
    explicit_failure = bool(explicit_failure or error or body.get("success") is False)
    payload = body.get("result")
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        if not explicit_failure:
            raise ValueError("provider result must be an object or null on an apparent success")
        provider_error_body, has_error_body = deepcopy(body), True
        payload = {}
    if payload.get("partial") is not None and not isinstance(payload["partial"], bool):
        raise ValueError("result.partial must be boolean or null")
    text = _string(payload.get("text", ""), "result.text")
    markdown = _string(payload.get("markdown", ""), "result.markdown")
    if text is None or markdown is None:
        raise ValueError("returned text/markdown must be strings when present")
    if has_error_body and not error:
        error = "Provider returned a non-object error payload; see provider_error_body"
    failure = bool(error or body.get("success") is False or (http_status is not None and http_status >= 400))
    answer = bool(text.strip() or markdown.strip())
    if failure:
        status = "partial" if answer else "failed"
    elif not answer:
        status = "no-answer" if body.get("success") is True else "failed"
    elif body.get("partial") is True or payload.get("partial") is True or envelope.get("result_state") == "partial" or body.get("success") is not True:
        status = "partial"
    else:
        status = "success"
    if data.get("capture_status") is not None:
        override = data["capture_status"]
        if not isinstance(override, str) or override not in STATUSES or (override == "success" and status != "success"):
            raise ValueError("capture_status cannot promote an incomplete/failed capture to success")
        if override == "no-answer" and answer or override == "partial" and not answer:
            raise ValueError("capture_status contradicts returned answer content")
        status = override
    oid = result["observation_id"]
    provider_entities = payload.get("entities")
    if provider_entities is not None and (not isinstance(provider_entities, list) or any(not isinstance(x, dict) for x in provider_entities)):
        raise ValueError("provider entities must be an array of objects or null")
    form = payload.get("followUpForm")
    if form is not None and not isinstance(form, dict):
        raise ValueError("followUpForm must be an object or null")
    hosted_html = _string(payload.get("html"), "html")
    if hosted_html is not None:
        _url(hosted_html, "html")
    search = params.get("disableWebSearch")
    if search is not None and not isinstance(search, bool):
        raise ValueError("disableWebSearch must be boolean")
    result.update({"capture_mode": "treg-import", "status": status,
                   "engine": ENDPOINTS[endpoint], "surface": "provider-described web capture",
                   "surface_provenance": "Treg catalog; consumer UI not independently observed",
                   "provider": "cloro", "gateway": "treg", "endpoint_id": endpoint,
                   "requested_geography": _string(params.get("country"), "request.country"),
                   "location_provenance": "requested country only; capture location unknown",
                   "request_settings": deepcopy(params),
                   "requested_search_mode": ("disabled" if search else "enabled") if endpoint.endswith("chatgpt.scrape") and search is not None else None,
                   "session_mode": "standalone request; upstream freshness unknown",
                   "captured_at": finish or start,
                   "capture_time_provenance": "client return time" if finish else "client start time" if start else "unknown",
                   "client_started_at": start, "client_finished_at": finish,
                   "elapsed_ms": _number(metadata.get("elapsed_ms"), "elapsed_ms"),
                   "cost_usd": _number(envelope.get("cost_usd"), "cost_usd"),
                   "gateway_call_id": _string(envelope.get("call_id"), "call_id"),
                   "model": _string(payload.get("model"), "result.model"),
                   "model_field_present": "model" in payload,
                   "raw_answer": text, "markdown": markdown,
                   "provider_sources": _rows(payload.get("sources", []), "sources", oid, "S"),
                   "citation_pills": _rows(payload.get("citationPills", []), "citationPills", oid, "C"),
                   "provider_entities": deepcopy(provider_entities),
                   "follow_up_form": deepcopy(form), "hosted_html_url": hosted_html,
                   "provider_map": deepcopy(payload.get("map")),
                   "provider_result_fields": list(payload),
                   "displayed_citations_provenance": "unknown; source/pill metadata is not verified UI evidence",
                   "provider_success": body.get("success"), "transport_status": http_status,
                   "mcp_is_error": envelope.get("_mcp_is_error"),
                   "error": deepcopy(error),
                   "routing_metadata": {key: deepcopy(envelope.get(key)) for key in
                                        ("served_via", "upstream_failed", "routed_tool", "suggestion", "replayed")},
                   "limitations": ["Model, verified geography, provider capture time, actual search execution, upstream session isolation and personalization may be unknown.",
                                   "Source records, citation pills and Markdown links are distinct; source support and hosted HTML were not inspected.",
                                   "Provider entities are candidates; no recommendations or ordinal ranks were inferred."]})
    if has_error_body:
        result["provider_error_body"] = provider_error_body
    return _add_links(result)


def normalize_capture(data: dict, *, observation_id: str, prompt_id: str,
                      exact_prompt: str, repeat_index: int = 1) -> dict:
    """Return a normalized observation without modifying the input.

    Unknown metadata remains null. ``displayed_citations`` is operator-declared
    only for manual imports; for Treg it stays empty with explicit uncertainty.
    Caller-supplied IDs identify an import, not an upstream model session.
    """
    if not isinstance(data, dict):
        raise ValueError("capture must be a JSON object")
    result = _base(observation_id, prompt_id, exact_prompt, repeat_index)
    if data.get("format") == "manual-v1":
        return _manual(data, result)
    if data.get("format") not in (None, "treg-v1"):
        raise ValueError("unsupported capture format")
    return _treg(data, result)
