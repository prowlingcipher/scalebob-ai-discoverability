"""Offline presentation regressions: evidence/state preservation, portability and sealing."""
import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace as Args
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import report_presentation as p
import export_branded_report as e
import discovery_automation as a
from build_automation_example import policy_for,run_job
from build_execution_example import build as build_w2


class Elements(HTMLParser):
    def __init__(self,text):
        super().__init__();self.elements=[];self.feed(text)
    def handle_starttag(self,tag,attrs):self.elements.append((tag,dict(attrs)))


class PresentationTests(unittest.TestCase):
    def test_approved_assets_match_pinned_inventory(self):
        provenance=json.loads((p.ASSETS/'provenance.json').read_text())
        self.assertEqual('scalebob-approved-report-assets',provenance['asset_set'])
        self.assertEqual(8,len(provenance['files']))
        self.assertNotIn('repository',provenance)
        self.assertNotIn('revision',provenance)
        for record in provenance['files'].values():
            self.assertEqual({'sha256'},set(record))
        for name,record in provenance['files'].items():
            self.assertEqual(record['sha256'],hashlib.sha256((p.ASSETS/name).read_bytes()).hexdigest(),name)

    def test_four_report_types_have_offline_fonts_logo_and_full_notices(self):
        for kind in p.KINDS:
            with self.subTest(kind=kind):
                result=p.render_markdown('# Example — summary\n\n## Limits\nUnverified C001. F001.',kind=kind)
                self.assertIn('Unverified',result);self.assertIn('evidence-ref',result)
                self.assertEqual(4,result.count('data:font/woff2;base64,'))
                for _,_,name in p.FONT_FILES:
                    self.assertIn(base64.b64encode((p.ASSETS/name).read_bytes()).decode(),result)
                self.assertIn((p.ASSETS/'Manrope-OFL.txt').read_text().splitlines()[0],result)
                self.assertIn('SIL OPEN FONT LICENSE',result)
                self.assertIn('not licensed under the toolkit MIT license',result)
                for tag,attrs in Elements(result).elements:
                    self.assertNotIn(tag,{'script','iframe','link','object'})
                    if 'src' in attrs:self.assertTrue(attrs['src'].startswith('data:image/svg+xml;base64,'))
                self.assertIn("default-src 'none'",result)

    def test_matching_light_and_dark_wordmarks(self):
        for theme in ('light','dark'):
            result=p.render_markdown('# Example',kind='context',theme=theme)
            image=next(attrs for tag,attrs in Elements(result).elements if tag=='img')
            self.assertEqual((p.ASSETS/f'scalebob-logo-{theme}.svg').read_bytes(),base64.b64decode(image['src'].split(',')[1]))
            self.assertEqual(('510','130'),(image['width'],image['height']))
        with self.assertRaises(ValueError):p.render_markdown('# Example',kind='context',theme='unknown')

    def test_untrusted_markup_and_link_schemes_stay_inert(self):
        result=p.render_markdown('# <script>alert(1)</script>\n## <img src=x onerror=x>\n[bad](javascript:alert) [bad](data:text/html,evil) [bad](//evil.example) [bad](https://[invalid) [ok](https://example.com) [file](./asset.md)',kind='context')
        els=Elements(result).elements
        self.assertNotIn('script',[tag for tag,_ in els])
        self.assertEqual(['https://example.com','./asset.md'],[attrs['href'] for tag,attrs in els if tag=='a'])
        self.assertIn('&lt;script&gt;',result)
        for url in ('javascript:x','file:///tmp/x','\\\\remote','https://evil\n.example','//remote','/absolute'):
            self.assertFalse(p.safe_link(url),url)

    def test_company_case_and_long_names_not_truncated(self):
        company='aSter International Infrastructure and Application Research Collective ' * 3
        self.assertEqual('aSter',p.company_name('# aSter — Company context','fallback'))
        result=p.render_markdown('# old title\nC001 is unknown.',kind='context',company=company)
        self.assertIn('<h1>'+company+'</h1>',result)
        self.assertNotIn('text-overflow:ellipsis',result);self.assertNotIn('line-clamp',result)

    def test_named_states_separate_approval_implementation_verification(self):
        states=[('awaiting-decision','not-executed','unknown','Pending review'),
            ('approved','not-executed','unknown','Approved · awaiting execution'),
            ('deferred','not-executed','unknown','Deferred'),('blocked','not-executed','unknown','Blocked'),
            ('approved','executed-unverified','unknown','Implemented · verification pending'),
            ('approved','executed','operator-verified','Completed · verification recorded'),
            ('approved','executed','verified-local','synthetic local test only'),
            ('rejected','not-executed','unknown','Rejected'),('revise','not-executed','unknown','Revision requested'),
            ('unknown','unknown','unknown','Other recorded state')]
        actions=[]
        for n,(decision,execution,verification,label) in enumerate(states):
            actions.append(dict(title=f'Fictional action {n}',source_action_id=f'A{n:03d}',action_key=f'K{n:020d}',revision=2,
                decision_state=decision,execution_state=execution,verification_state=verification,
                decision_request='Review the exact revision; no publication.',artifact_ref=f'assets/A{n:03d}.md'))
        original=json.dumps(actions,sort_keys=True)
        result=p.render_markdown('# Fictional\n## Decisions and execution\nOld count-only summary\n## Next and limits\nNo causal outcome.',kind='automation',actions=actions)
        for n,(_,_,_,label) in enumerate(states):
            self.assertIn(f'Fictional action {n}',result);self.assertIn(label,result)
        self.assertEqual(10,result.count('<article class="action">'))
        self.assertIn('Approval is not implementation or a verified outcome',result)
        self.assertIn('No causal outcome.',result);self.assertNotIn('Old count-only summary',result)
        self.assertEqual(original,json.dumps(actions,sort_keys=True))

    def test_action_titles_are_literal_and_empty_states_explicit(self):
        result=p.action_register([dict(title='[inject](https://example.com)',source_action_id='A001',artifact_ref='asset.md',decision_state='blocked')])
        links=[attrs['href'] for tag,attrs in Elements(result).elements if tag=='a']
        self.assertEqual(['asset.md'],links)
        self.assertIn('None recorded: Pending review',result)
        empty=p.action_register([])
        self.assertNotIn('<article',empty);self.assertIn('Completed · verification recorded',empty)


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='synthetic-brand-');self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.context=self.base/'context'
        shutil.copytree(ROOT/'examples/sample-company',self.context)
        self.output=self.base/'report'

    def test_context_export_read_only_portable_without_pdf_dependency(self):
        before=e.w2.files(self.context)
        with patch.object(e,'export_pdf',side_effect=AssertionError('PDF must remain optional')):
            e.export('context',self.context,self.output)
        self.assertEqual(before,e.w2.files(self.context))
        self.assertEqual('PASS',e.check(self.context,self.output)['validation'])
        self.assertTrue((self.output/'licenses/IBM-Plex-Mono-OFL.txt').is_file())
        self.assertFalse((self.output/'founder-summary.pdf').exists())
        moved=self.base/'moved';shutil.move(self.output,moved)
        self.assertEqual('PASS',e.check(self.context,moved)['validation'])
        self.assertIn('Structural validation does not prove truth', (moved/'founder-summary.md').read_text())

    def test_supplied_summary_preserved_byte_for_byte(self):
        summary='# Fictional founder summary\n\nDraft; contradictory C001 remains unknown.\n'
        (self.context/'founder-summary.md').write_text(summary)
        e.export('context',self.context,self.output)
        self.assertEqual(summary,(self.output/'founder-summary.md').read_text())
        self.assertIn('contradictory', (self.output/'founder-summary.html').read_text())

    def test_export_refuses_source_write_and_overwrite(self):
        before=e.w2.files(self.context)
        with self.assertRaisesRegex(ValueError,'outside the source'):e.export('context',self.context,self.context/'presentation')
        e.export('context',self.context,self.output);out=e.w2.files(self.output)
        with self.assertRaisesRegex(ValueError,'must be new'):e.export('context',self.context,self.output)
        self.assertEqual(before,e.w2.files(self.context));self.assertEqual(out,e.w2.files(self.output))

    def test_git_destination_refused(self):
        git_root=self.base/'synthetic-git';(git_root/'.git').mkdir(parents=True)
        (git_root/'.git/HEAD').write_text('ref: refs/heads/main\n')
        with self.assertRaisesRegex(ValueError,'outside Git'):e.export('context',self.context,git_root/'company-output')
        self.assertFalse((git_root/'company-output').exists())

    def test_invalid_context_refused_without_output(self):
        (self.context/'sources.csv').unlink()
        with self.assertRaises(ValueError):e.export('context',self.context,self.output)
        self.assertFalse(self.output.exists())

    def test_stale_source_or_modified_output_detected(self):
        e.export('context',self.context,self.output)
        path=self.output/'founder-summary.html';original=path.read_bytes();path.write_text('changed')
        with self.assertRaisesRegex(ValueError,'outputs changed'):e.check(self.context,self.output)
        path.write_bytes(original);(self.context/'founder-summary.md').write_text('new reviewed summary')
        with self.assertRaisesRegex(ValueError,'source package changed'):e.check(self.context,self.output)

    def test_changed_renderer_requires_new_export(self):
        e.export('context',self.context,self.output)
        with patch.object(e,'renderer_inventory',return_value={'changed':'renderer'}):
            with self.assertRaisesRegex(ValueError,'renderer or brand assets changed'):e.check(self.context,self.output)

    def test_pdf_failure_never_seals_partial_export(self):
        before=e.w2.files(self.context)
        with patch.object(e,'export_pdf',side_effect=ValueError('optional browser missing')):
            with self.assertRaisesRegex(ValueError,'browser missing'):e.export('context',self.context,self.output,pdf=True)
        self.assertEqual(before,e.w2.files(self.context));self.assertFalse(self.output.exists())
        self.assertFalse(list(self.base.glob('.report-*')))

    def test_missing_optional_pdf_module_explained(self):
        with patch.dict(sys.modules,{'playwright.sync_api':None}):
            with self.assertRaisesRegex(ValueError,'PDF is optional'):e.export_pdf(self.base/'x.html',self.base/'x.pdf')

    def test_execution_native_render_and_readonly_export_keep_markdown_and_history(self):
        run=self.base/'execution';build_w2(run,decisions=False)
        before=e.w2.files(run);old_md=(run/'execution-brief.md').read_bytes()
        self.assertIn('ScaleBob report presentation',(run/'execution-brief.html').read_text())
        e.export('execution',run,self.output)
        self.assertEqual(old_md,(self.output/'execution-brief.md').read_bytes())
        self.assertEqual(before,e.w2.files(run));self.assertEqual('PASS',e.check(run,self.output)['validation'])
        self.assertTrue((self.output/'assets/A001-page-change.md').is_file())

    def test_automation_export_uses_current_ledger_without_new_cycle_or_decision(self):
        source=self.base/'execution';build_w2(source,decisions=False)
        root=self.base/'workspace';policy=self.base/'policy.json';policy.write_bytes(a.json_bytes(policy_for(source/'upstream')))
        a.init(Args(workspace=root,policy=policy,w1=source/'upstream',w2=source,prior_w1=source/'upstream'))
        run_job(root,{'trigger_id':'presentation-only-fixture','trigger_type':'ad-hoc','data_mode':'synthetic'})
        before=e.w2.files(root);e.export('automation',root,self.output)
        self.assertEqual(before,e.w2.files(root));self.assertEqual('PASS',e.check(root,self.output)['validation'])
        self.assertEqual((root/'recurring-brief.md').read_bytes(),(self.output/'recurring-brief.md').read_bytes())
        for action in a.latest_actions(root,a.load(root)[0]).values():
            self.assertIn(action['title'],(self.output/'recurring-brief.html').read_text())

    def test_workshop_intelligence_native_render_and_export_preserve_currentness(self):
        source=self.base/'intelligence';research=ROOT/'examples/discovery/workshop'
        result=subprocess.run([sys.executable,str(ROOT/'scripts/discovery_intelligence.py'),'init',
            '--context',str(ROOT/'examples/revisions/approved'),'--prompts',str(research/'buyer-prompts.csv'),
            '--research',str(research),'--run',str(source),'--run-id','synthetic-branding-001',
            '--scope','Fictional onboarding selection','--synthetic','--mode','workshop'],capture_output=True,text=True)
        self.assertEqual(0,result.returncode,result.stderr)
        before=e.w2.files(source);e.export('intelligence',source,self.output)
        self.assertEqual(before,e.w2.files(source));self.assertEqual('PASS',e.check(source,self.output)['validation'])
        self.assertEqual((source/'intelligence-brief.md').read_bytes(),(self.output/'intelligence-brief.md').read_bytes())
        self.assertIn('BLOCKED',(self.output/'intelligence-brief.html').read_text())

    def test_legacy_without_concise_brief_requires_existing_report_workflow(self):
        source=self.base/'legacy';shutil.copytree(ROOT/'examples/discovery/worked',source)
        with self.assertRaisesRegex(ValueError,'legacy run has no concise'):e.export('intelligence',source,self.output)
        self.assertFalse(self.output.exists())


if __name__=='__main__':unittest.main()
