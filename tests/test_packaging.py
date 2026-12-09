"""Static delivery gates; these do not certify facts or model behavior."""
from pathlib import Path
import csv
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/company-discoverability-context"


class PackagingTests(unittest.TestCase):
    def test_revision_source_records_are_append_only(self):
        packs = [ROOT / "examples" / path for path in
                 ("sample-company", "revisions/approved", "revisions/maintained-draft")]
        sources = []
        for pack in packs:
            with (pack / "sources.csv").open(encoding="utf-8", newline="") as handle:
                sources.append({row["source_id"]: row for row in csv.DictReader(handle)})
        for i in (1, 2):
            for sid, record in sources[i - 1].items():
                self.assertEqual(record, sources[i][sid], f"Historical evidence {sid} changed")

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
        for path in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")]:
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if "://" in target or target.startswith("#"):
                    continue
                with self.subTest(path=path, target=target):
                    self.assertTrue((path.parent / target.split("#")[0]).exists())

    def test_required_delivery_files(self):
        paths = [
            "START-HERE.md", "ATTRIBUTION.md", "scripts/validate_context.py",
            "skills/company-discoverability-context/SKILL.md",
            "skills/company-discoverability-context/references/research-protocol.md",
            "skills/company-discoverability-context/references/evidence-standard.md",
            "skills/company-discoverability-context/references/founder-validation.md",
            "skills/company-discoverability-context/assets/company-profile.md",
            "skills/company-discoverability-context/assets/sources.csv",
            "skills/company-discoverability-context/assets/review-questions.md",
            "examples/sample-company/company-profile.md",
            "examples/sample-company/sources.csv",
            "examples/sample-company/review-questions.md",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file())
                self.assertGreater((ROOT / path).stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
