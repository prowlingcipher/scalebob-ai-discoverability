"""Portable Module 01 delivery checks, not a test of an actual chat runtime."""

import csv
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL_RELATIVE = Path("skills/buyer-discovery-intelligence")
SKILL = ROOT / SKILL_RELATIVE


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


contract = load_module("discovery_packaging_contract", ROOT / "scripts/discovery_contract.py")


class DiscoveryPackagingTests(unittest.TestCase):
    def test_skill_frontmatter_and_local_links(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        frontmatter, body = text[4:].split("\n---", 1)
        name = re.search(r"^name: (.+)$", frontmatter, re.M)
        description = re.search(r"^description: (.+)$", frontmatter, re.M)
        self.assertIsNotNone(name)
        self.assertEqual(name.group(1), SKILL.name)
        self.assertRegex(name.group(1), r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        self.assertLessEqual(len(name.group(1)), 64)
        self.assertIsNotNone(description)
        self.assertTrue(0 < len(description.group(1)) <= 1024)
        self.assertLess(len(body.splitlines()), 500)
        documents = [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md"),
                     ROOT / "docs/discovery-quickstart.md"]
        for document in documents:
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
                if "://" in target or target.startswith("#"):
                    continue
                with self.subTest(document=document, target=target):
                    self.assertTrue((document.parent / target.split("#")[0]).exists(), target)

    def test_csv_templates_use_the_versioned_contract(self):
        headers = {
            "buyer-prompts.csv": contract.PROMPT_COLUMNS,
            "findings.csv": contract.FINDING_COLUMNS,
            "citation-opportunities.csv": contract.CITATION_COLUMNS,
        }
        for name, expected in headers.items():
            with self.subTest(template=name):
                with (SKILL / "assets" / name).open(encoding="utf-8", newline="") as handle:
                    rows = list(csv.reader(handle, strict=True))
                self.assertEqual(rows[0], list(expected))
                for row in rows[1:]:
                    self.assertEqual(len(row), len(expected))

    def test_json_templates_are_portable_and_explicit(self):
        assets = SKILL / "assets"
        manifest = json.loads((assets / "run-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema_version"], contract.SCHEMA_VERSION)
        manual = json.loads((assets / "manual-capture.json").read_text(encoding="utf-8"))
        self.assertEqual(manual["format"], "manual-v1")
        self.assertTrue({"exact_prompt", "engine", "surface", "captured_at", "status",
                         "text", "displayed_citations", "limitations"}.issubset(manual))
        self.assertIsInstance(manual["displayed_citations"], list)
        observations = (assets / "observations.jsonl").read_text(encoding="utf-8")
        for line in observations.splitlines():
            if line.strip():
                self.assertIsInstance(json.loads(line), dict)
        self.assertGreater((assets / "discovery-report.md").stat().st_size, 0)

    def test_bundle_is_current_and_contains_the_complete_contract(self):
        builder = load_module("discovery_packaging_builder", ROOT / "scripts/build_discovery_chat_bundle.py")
        bundle = builder.build_bundle()
        self.assertEqual((ROOT / builder.DESTINATION).read_text(encoding="utf-8"), bundle)
        required = {
            SKILL_RELATIVE / "SKILL.md",
            *(SKILL_RELATIVE / "references" / name for name in
              ("contract.md", "workflow.md", "collection.md", "interpretation.md")),
            *(SKILL_RELATIVE / "assets" / name for name in
              ("buyer-prompts.csv", "observations.jsonl", "findings.csv",
               "citation-opportunities.csv", "discovery-report.md", "run-manifest.json",
               "manual-capture.json")),
            Path("LICENSE"),
        }
        self.assertTrue(required.issubset(set(builder.SOURCES)))
        self.assertEqual(len(builder.SOURCES), len(set(builder.SOURCES)))
        for source in builder.SOURCES:
            with self.subTest(source=source):
                self.assertEqual(bundle.count(f"===== BEGIN FILE: {source.as_posix()} ====="), 1)
                self.assertEqual(bundle.count(f"===== END FILE: {source.as_posix()} ====="), 1)
                self.assertIn((ROOT / source).read_text(encoding="utf-8").rstrip(), bundle)
        self.assertIn("Permission is hereby granted", bundle)

    def test_bundle_check_works_from_another_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            completed = subprocess.run(
                [sys.executable, str(ROOT / "scripts/build_discovery_chat_bundle.py"), "--check"],
                cwd=directory, capture_output=True, text=True,
            )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    unittest.main()
