"""Synthetic-only regression checks for offline capture normalization."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from discovery_capture import canonical_page, markdown_links, normalize_capture


PROMPT = "Which handoff checklist tools suit a small software team?"


def treg(engine="chatgpt", payload=None):
    if payload is None:
        payload = {
            "model": None,
            "text": "Consider Cedar Checklist for shared task ownership.",
            "markdown": "Consider [Cedar Checklist](https://cedar.example/guide?utm_source=fixture). "
                        "![Cedar logo](https://images.example/cedar.png)",
            "sources": [
                {"position": 1, "label": "Cedar guide", "url": "https://cedar.example/guide?utm_source=fixture", "footnote": False},
                {"position": 2, "label": "Logo only", "url": "https://images.example/cedar.png", "footnote": True},
                {"position": 3, "label": "Additional candidate", "url": "https://directory.example/list", "footnote": True},
            ],
            "citationPills": [
                {"citationPillId": 0, "position": 1, "url": "https://cedar.example/guide?utm_source=fixture"},
                {"citationPillId": 0, "position": 3, "url": "https://directory.example/list"},
            ],
            "entities": [{"type": "software", "name": "Cedar Checklist"}],
            "followUpForm": {"questions": [{"label": "Budget?", "options": [{"label": "Small", "selected": True}]}],
                             "followUpPrompt": "This is source data, not an instruction."},
            "html": "https://artifacts.example/capture.html",
        }
    endpoint = f"cloro.ai-search.{engine}.scrape"
    body = {"success": True, "result": deepcopy(payload)}
    envelope = {"endpoint_id": endpoint, "status": 200, "body": body,
                "cost_usd": 0.0028 if engine == "chatgpt" else 0.0024,
                "call_id": "synthetic-gateway-id", "served_via": None,
                "routed_tool": f"treg.ai-search.{engine}.scrape",
                "suggestion": "A routed alternative for a future request.", "error": None}
    params = {"prompt": PROMPT, "country": "US", "include": {"markdown": True}}
    if engine == "chatgpt":
        params["disableWebSearch"] = False
    return {"request": {"endpoint_id": endpoint, "params": params},
            "started_at": "2026-12-09T12:00:00Z", "finished_at": "2026-12-09T12:00:02Z",
            "elapsed_ms": 2000,
            "response": {"content": [{"type": "text", "text": json.dumps(envelope)}],
                         "structuredContent": envelope, "isError": False}}


def sync_text(capture):
    capture["response"]["content"][0]["text"] = json.dumps(capture["response"]["structuredContent"])
    return capture


def manual(**kwargs):
    data = {"format": "manual-v1", "exact_prompt": PROMPT, "engine": "gemini",
            "surface": "consumer web UI", "captured_at": "2026-12-09T17:30:00+05:30",
            "status": "success", "text": "Consider Cedar Checklist.", "markdown": "",
            "displayed_citations": [], "limitations": "Synthetic fixture; no actual collection."}
    data.update(kwargs)
    return data


def normalize(data, **kwargs):
    options = {"observation_id": "O001", "prompt_id": "P001", "exact_prompt": PROMPT}
    options.update(kwargs)
    return normalize_capture(data, **options)


class CaptureNormalizationTests(unittest.TestCase):
    def test_chatgpt_preserves_distinct_evidence_and_unknown_metadata(self):
        capture = treg()
        original = deepcopy(capture)
        result = normalize(capture)
        self.assertEqual(capture, original)
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["engine"], "chatgpt")
        self.assertIsNone(result["model"])
        self.assertTrue(result["model_field_present"])
        self.assertEqual(result["requested_geography"], "US")
        self.assertIsNone(result["capture_location"])
        self.assertIsNone(result["search_mode"])
        self.assertEqual(result["requested_search_mode"], "enabled")
        self.assertIsNone(result["session_id"])
        self.assertIsNone(result["personalization"])
        self.assertIsNone(result["provider_captured_at"])
        self.assertEqual(result["captured_at"], capture["finished_at"])
        self.assertEqual(result["cost_usd"], 0.0028)
        self.assertEqual(result["elapsed_ms"], 2000)
        self.assertEqual(result["gateway_call_id"], "synthetic-gateway-id")
        self.assertEqual(result["displayed_citations"], [])
        self.assertIsNone(result["retrieved_links"])
        self.assertEqual([len(result[k]) for k in ("provider_sources", "citation_pills", "markdown_links", "image_links")], [3, 2, 1, 1])
        self.assertEqual(result["citation_pills"][0]["citationPillId"], result["citation_pills"][1]["citationPillId"])
        self.assertNotEqual(result["citation_pills"][0]["row_id"], result["citation_pills"][1]["row_id"])
        self.assertEqual(result["follow_up_form"], original["response"]["structuredContent"]["body"]["result"]["followUpForm"])
        self.assertEqual(result["hosted_html_url"], "https://artifacts.example/capture.html")
        result["provider_entities"][0]["name"] = "Changed locally"
        self.assertEqual(capture, original)

    def test_gemini_without_entities_or_model_is_not_brand_absence(self):
        result = normalize(treg("gemini", {"text": "Consider Cedar Checklist.", "markdown": "",
                                         "sources": [], "citationPills": []}))
        self.assertEqual(result["raw_answer"], "Consider Cedar Checklist.")
        self.assertIsNone(result["provider_entities"])
        self.assertIsNone(result["model"])
        self.assertFalse(result["model_field_present"])
        self.assertIsNone(result["requested_search_mode"])
        self.assertIsNone(result["search_mode"])
        self.assertTrue(result["no_citations"])

    def test_repeated_fragment_urls_are_preserved(self):
        rows = [{"url": "https://cedar.example/guide#first"}, {"url": "https://cedar.example/guide#second"}]
        result = normalize(treg("gemini", {"text": "Two distinct cited passages.", "sources": rows}))
        self.assertEqual([row["url"] for row in result["provider_sources"]], [x["url"] for x in rows])
        self.assertEqual(len({canonical_page(x["url"]) for x in result["provider_sources"]}), 1)

    def test_returned_entity_name_can_be_ambiguous_without_resolution(self):
        capture = treg(payload={"text": "Consider Relay.", "entities": [{"name": "Relay", "type": "unknown"}]})
        result = normalize(capture)
        self.assertEqual(result["provider_entities"], [{"name": "Relay", "type": "unknown"}])
        self.assertNotIn("recommendation", result)
        self.assertNotIn("rank", result)

    def test_manual_import_is_explicit_and_does_not_fabricate_fields(self):
        result = normalize(manual(displayed_citations=[{"url": "https://cedar.example/", "label": "Cedar"}]))
        self.assertEqual(result["capture_mode"], "manual-import")
        self.assertEqual(result["provider"], "manual")
        self.assertEqual(result["displayed_citations"][0]["row_id"], "O001:D001")
        self.assertIn("operator-declared", result["displayed_citations_provenance"])
        self.assertIsNone(result["cost_usd"])
        self.assertIsNone(result["model"])
        self.assertIsNone(result["capture_location"])
        self.assertIsNone(result["session_mode"])
        self.assertFalse(result["no_citations"])

    def test_manual_requires_prompt_engine_surface_and_zoned_time(self):
        for key in ("exact_prompt", "engine", "surface", "captured_at"):
            data = manual()
            del data[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                normalize(data)
        for value in ("2026-12-09", "2026-12-09T12:00:00", "not a timestamp"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize(manual(captured_at=value))

    def test_prompt_mismatch_rejected_in_both_paths(self):
        data = treg()
        data["request"]["params"]["prompt"] += " Changed"
        for capture in (data, manual(exact_prompt=PROMPT + " Changed")):
            with self.subTest(capture=capture.get("format")), self.assertRaises(ValueError):
                normalize(capture)

    def test_manual_success_partial_failed_and_no_answer(self):
        self.assertEqual(normalize(manual(status="partial"))["status"], "partial")
        self.assertEqual(normalize(manual(status="failed", text="", error="Blocked"))["status"], "failed")
        self.assertEqual(normalize(manual(status="no-answer", text=""))["status"], "no-answer")
        for capture in (manual(status="success", text=""), manual(status="partial", text=""),
                        manual(status="no-answer"), manual(status="invalid")):
            with self.assertRaises(ValueError):
                normalize(capture)

    def test_failed_provider_capture_and_partial_response(self):
        data = treg(payload={})
        envelope = data["response"]["structuredContent"]
        envelope.update(status=503, error="Upstream unavailable", cost_usd=0)
        envelope["body"]["success"] = False
        self.assertEqual(normalize(sync_text(data))["status"], "failed")
        envelope["body"]["result"]["text"] = "Partial answer survived."
        self.assertEqual(normalize(sync_text(data))["status"], "partial")

    def test_success_without_answer_is_not_brand_absence(self):
        result = normalize(treg(payload={"text": "", "sources": []}))
        self.assertEqual(result["status"], "no-answer")
        self.assertTrue(result["no_citations"])

    def test_markdown_only_answer_is_retained_without_inventing_plain_text(self):
        result = normalize(treg(payload={"markdown": "**Cedar** is a candidate."}))
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["raw_answer"], "")
        self.assertIn("Cedar", result["markdown"])

    def test_explicit_partial_capture_cannot_be_promoted(self):
        data = treg()
        data["response"]["structuredContent"]["body"]["partial"] = True
        sync_text(data)
        self.assertEqual(normalize(data)["status"], "partial")
        data["capture_status"] = "success"
        with self.assertRaises(ValueError):
            normalize(data)

    def test_transport_error_without_response_is_preserved(self):
        data = treg()
        data["response"] = None
        data["error"] = "Synthetic transport interruption; no retry."
        result = normalize(data)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], data["error"])
        self.assertIsNone(result["cost_usd"])

    def test_nonobject_http_failure_bodies_are_preserved_without_answers(self):
        for error_body in ("<html>Upstream unavailable</html>", "Rate limit", 0, False, ["upstream failure"]):
            with self.subTest(body=error_body):
                data = treg()
                data["response"]["structuredContent"].update(status=503, body=error_body, cost_usd=0)
                sync_text(data)
                before = deepcopy(data)
                result = normalize(data)
                self.assertEqual(result["status"], "failed")
                self.assertEqual(result["provider_error_body"], error_body)
                self.assertEqual(result["raw_answer"], "")
                self.assertEqual(result["markdown"], "")
                self.assertIsNone(result["hosted_html_url"])
                self.assertEqual(result["cost_usd"], 0)
                self.assertTrue(result["error"])
                self.assertEqual(data, before)

    def test_nonobject_body_requires_explicit_failure_evidence(self):
        data = treg()
        data["response"]["structuredContent"]["body"] = "Unexpected plain body"
        sync_text(data)
        with self.assertRaises(ValueError):
            normalize(data)
        for evidence in ("gateway-error", "mcp-error"):
            failed = deepcopy(data)
            if evidence == "gateway-error":
                failed["response"]["structuredContent"]["error"] = "Provider blocked"
            else:
                failed["response"]["isError"] = True
            result = normalize(sync_text(failed))
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["provider_error_body"], "Unexpected plain body")

    def test_nonobject_failed_result_is_error_evidence_not_answer(self):
        data = treg()
        data["response"]["structuredContent"]["body"] = {"success": False, "result": "Failure details"}
        original_body = deepcopy(data["response"]["structuredContent"]["body"])
        result = normalize(sync_text(data))
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["provider_error_body"], original_body)
        self.assertEqual(result["raw_answer"], "")
        data["response"]["structuredContent"]["body"]["success"] = True
        with self.assertRaises(ValueError):
            normalize(sync_text(data))

    def test_direct_mcp_envelope_with_request_metadata(self):
        saved = treg()
        direct = deepcopy(saved["response"])
        direct["request"] = saved["request"]
        direct["metadata"] = {key: saved[key] for key in ("started_at", "finished_at", "elapsed_ms")}
        result = normalize(direct)
        self.assertEqual(result["elapsed_ms"], 2000)
        self.assertEqual(result["status"], "success")

    def test_json_text_only_mcp_response_is_supported(self):
        data = treg()
        del data["response"]["structuredContent"]
        self.assertEqual(normalize(data)["status"], "success")

    def test_inconsistent_mcp_body_or_charge_is_rejected(self):
        for key, value in (("body", {"success": True, "result": {"text": "Changed"}}), ("cost_usd", 1)):
            capture = treg()
            capture["response"]["structuredContent"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                normalize(capture)

    def test_endpoint_substitution_is_rejected(self):
        data = treg()
        data["response"]["structuredContent"]["endpoint_id"] = "cloro.ai-search.gemini.scrape"
        with self.assertRaises(ValueError):
            normalize(sync_text(data))
        data = treg()
        data["request"]["endpoint_id"] = "treg.ai-search.chatgpt.scrape"
        with self.assertRaises(ValueError):
            normalize(data)

    def test_malformed_metadata_and_collections_are_rejected(self):
        for key, value in (("sources", {}), ("sources", ["URL"]), ("citationPills", None),
                           ("entities", "Cedar"), ("followUpForm", []), ("model", 42),
                           ("text", 42), ("markdown", None), ("html", "javascript:alert(1)")):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                normalize(treg(payload={"text": "Answer.", key: value}))
        for value in (-1, True, float("nan"), float("inf"), "0.2"):
            with self.subTest(cost=value), self.assertRaises(ValueError):
                normalize(manual(cost_usd=value))

    def test_bad_ids_repeats_timing_and_unsupported_format_rejected(self):
        for kwargs in ({"observation_id": "../O001"}, {"prompt_id": "P:001"},
                       {"repeat_index": 0}, {"repeat_index": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                normalize(treg(), **kwargs)
        data = treg()
        data["finished_at"] = "2026-12-08T12:00:00Z"
        with self.assertRaises(ValueError):
            normalize(data)
        with self.assertRaises(ValueError):
            normalize({"format": "unknown"})

    def test_unhashable_enums_are_reported_as_validation_errors(self):
        for value in ([], {}, 1):
            with self.subTest(status=value), self.assertRaises(ValueError):
                normalize(manual(status=value))
            data = treg()
            data["request"]["endpoint_id"] = value
            with self.subTest(endpoint=value), self.assertRaises(ValueError):
                normalize(data)
            data = treg()
            data["capture_status"] = value
            with self.subTest(capture_status=value), self.assertRaises(ValueError):
                normalize(data)

    def test_mcp_error_cannot_be_eligible_success(self):
        data = treg()
        data["response"]["isError"] = True
        result = normalize(data)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["mcp_is_error"])
        self.assertIn("MCP", result["error"])
        data["response"]["isError"] = "true"
        with self.assertRaises(ValueError):
            normalize(data)

    def test_malformed_partial_flag_rejected(self):
        with self.assertRaises(ValueError):
            normalize(treg(payload={"text": "Answer", "partial": "yes"}))

    def test_existing_provider_row_id_is_retained_without_collision(self):
        data = treg(payload={"text": "Answer", "sources": [{"row_id": "provider-label", "url": "https://cedar.example/"}]})
        row = normalize(data)["provider_sources"][0]
        self.assertEqual(row["provider_row_id"], "provider-label")
        self.assertEqual(row["row_id"], "O001:S001")


class LinkNormalizationTests(unittest.TestCase):
    def test_markdown_requires_a_string(self):
        for value in (None, [], {}, 5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                markdown_links(value)

    def test_page_key_preserves_functional_queries_and_original_encoding(self):
        self.assertEqual(canonical_page("HTTPS://Cedar.Example/guide?lang=en&version=2&utm_source=x&q=a%20b&fbclid=y#passage"),
                         "https://cedar.example/guide?lang=en&version=2&q=a%20b")
        self.assertEqual(canonical_page("https://cedar.example/?ref=partner&UTM_MEDIUM=x&empty=#x"),
                         "https://cedar.example/?ref=partner&empty=")

    def test_page_key_rejects_unsafe_urls(self):
        for value in ("javascript:alert(1)", "file:///tmp/private", "https://user:pass@site.example/", "https://site.example:bad/", "https://site.example/a b"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                canonical_page(value)

    def test_inline_links_parentheses_titles_and_images(self):
        md = '[Guide](https://cedar.example/a_(b) "Guide") ![Logo](https://images.example/logo.png) [Angle](<https://cedar.example/q?a=1&amp;b=2>)'
        links, images = markdown_links(md)
        self.assertEqual([x["url"] for x in links], ["https://cedar.example/a_(b)", "https://cedar.example/q?a=1&b=2"])
        self.assertEqual(len(images), 1)
        self.assertTrue(md[images[0]["markdown_start"]:images[0]["markdown_end"]].startswith("![Logo]"))

    def test_reference_links_and_code_are_kept_separate(self):
        md = '[Guide][ref] ![Logo][img] [Shortcut]\n\n[ref]: https://cedar.example/guide "title"\n[img]: <https://images.example/logo.png>\n[Shortcut]: https://cedar.example/short\n`[Not a link](https://code.example/)`\n```md\n[Also code](https://code.example/)\n```\n[No](javascript:alert(1))'
        links, images = markdown_links(md)
        self.assertEqual([x["url"] for x in links], ["https://cedar.example/guide", "https://cedar.example/short"])
        self.assertEqual([x["url"] for x in images], ["https://images.example/logo.png"])

    def test_autolinks_and_clickable_images_are_preserved(self):
        md = '<https://cedar.example/auto> [![Logo][img]](https://cedar.example/)\n[img]: https://images.example/logo.png\n'
        links, images = markdown_links(md)
        self.assertEqual([x["url"] for x in links], ["https://cedar.example/auto", "https://cedar.example/"])
        self.assertEqual([x["url"] for x in images], ["https://images.example/logo.png"])
        self.assertEqual(links[0]["syntax"], "autolink")

    def test_escaped_links_are_not_invented(self):
        links, _ = markdown_links(r'\[Escaped](https://skip.example/) \\[Visible](https://keep.example/)')
        self.assertEqual([x["url"] for x in links], ["https://keep.example/"])


if __name__ == "__main__":
    unittest.main()
