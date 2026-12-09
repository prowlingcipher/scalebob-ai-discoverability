"""Packaging checks work without Git and fail on changed or injected files."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import verify_release as v


class ReleaseVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='synthetic-release-');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        for directory in ('release','assets/reports'): (self.root/directory).mkdir(parents=True)
        (self.root/'README.md').write_text('# Example\n\n[Details](details.md#details)\n')
        (self.root/'details.md').write_text('# Details\nSynthetic release verification fixture.\n')
        (self.root/'assets/reports/provenance.json').write_text('{"files":{}}\n')
        self.seal()

    def seal(self):
        files=sorted({p.relative_to(self.root).as_posix() for p in self.root.rglob('*') if p.is_file()}|{'release/allowlist.json','SHA256SUMS.json'})
        (self.root/'release/allowlist.json').write_text(json.dumps({'files':files}))
        (self.root/'SHA256SUMS.json').write_text(json.dumps({n:v.sha(self.root/n) for n in files if n!='SHA256SUMS.json'}))

    def test_no_git_required_and_tampering_detected(self):
        self.assertFalse((self.root/'.git').exists());self.assertEqual('PASS',v.verify(self.root)['validation'])
        (self.root/'details.md').write_text('Changed payload')
        with self.assertRaisesRegex(ValueError,'Hash mismatch'):v.verify(self.root)

    def test_unlisted_file_is_not_silently_distributed(self):
        (self.root/'unintended-company-data.txt').write_text('Synthetic accidental file')
        with self.assertRaisesRegex(ValueError,'File inventory differs'):v.verify(self.root)

    def test_missing_anchor_detected_after_valid_hashes(self):
        (self.root/'README.md').write_text('[Broken](details.md#absent)\n');self.seal()
        with self.assertRaisesRegex(ValueError,'missing anchor'):v.verify(self.root)

    def test_escaping_manifest_path_refused(self):
        (self.root/'release/allowlist.json').write_text('{"files":["../outside.txt"]}')
        with self.assertRaisesRegex(ValueError,'Unsafe allowlist path'):v.verify(self.root)

    def test_unlisted_hash_path_refused(self):
        (self.root/'SHA256SUMS.json').write_text('{"../outside.txt":"not-a-hash"}')
        with self.assertRaisesRegex(ValueError,'Hash inventory differs'):v.verify(self.root)


if __name__=='__main__':unittest.main()
