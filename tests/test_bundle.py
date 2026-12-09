"""The chat path must carry the complete canonical instructions and notices."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_chat_bundle", ROOT / "scripts/build_chat_bundle.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class BundleTests(unittest.TestCase):
    def test_committed_bundle_matches_sources(self):
        self.assertEqual(
            (ROOT / builder.DESTINATION).read_text(encoding="utf-8"),
            builder.build_bundle(),
        )

    def test_complete_sources_and_notice_included(self):
        bundle = builder.build_bundle()
        for relative in builder.SOURCES:
            with self.subTest(source=relative):
                self.assertEqual(bundle.count(f"===== BEGIN FILE: {relative.as_posix()} ====="), 1)
                self.assertIn((ROOT / relative).read_text(encoding="utf-8").rstrip(), bundle)
        self.assertIn("Permission is hereby granted", bundle)

    def test_check_runs_outside_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/build_chat_bundle.py"), "--check"],
                cwd=directory, capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_source_change_changes_generated_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in builder.SOURCES:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text((ROOT / relative).read_text(encoding="utf-8"), encoding="utf-8")
            original = builder.build_bundle(root)
            changed = root / builder.SOURCES[1]
            changed.write_text(changed.read_text(encoding="utf-8") + "\nExplicit review addition.\n", encoding="utf-8")
            self.assertNotEqual(original, builder.build_bundle(root))


if __name__ == "__main__":
    unittest.main()
