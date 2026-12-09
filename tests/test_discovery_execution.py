"""Workflow 2 acceptance: fictional sources only; no network or external execution."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace as Args
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import discovery_execution as w
from build_execution_example import build

class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='synthetic-execution-test-')
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        self.run=self.base/'run'
        build(self.run,decisions=False)

    def manifest(self): return w.read_json(self.run/'execution-manifest.json')
    def rows(self): return w.read_csv(self.run/'action-plan.csv',w.ACTION_COLUMNS)
    def write(self,rows): (self.run/'action-plan.csv').write_bytes(w.csv_bytes(w.ACTION_COLUMNS,rows))
    def change(self,**fields):
        rows=self.rows(); rows[0].update(fields); self.write(rows)
    def approve(self,aid='A001',**changes):
        s=self.manifest()['actions'][aid]
        d=dict(run=self.run,action=aid,revision=s['revision'],fingerprint=s['fingerprint'],
            decision='approve',reviewer='Fictional reviewer',role='synthetic-reviewer',
            authority='Synthetic test instruction',notes='Fictional review only; no external authorization.')
        d.update(changes)
        return w.decide(Args(**d))
    def fail_prepare(self,**fields):
        self.change(**fields)
        with self.assertRaises((ValueError,OSError)): w.prepare(self.run)

    def test_example_spans_three_lanes_and_four_claim_modes(self):
        w.load(self.run,current=True)
        self.assertEqual({'A','B','C'},{a['lane'] for a in self.rows()})
        self.assertEqual(4,len(self.manifest()['actions']))

    def test_source_snapshot_complete_and_unchanged(self):
        self.assertEqual(w.files(ROOT/'examples/discovery/worked'),w.files(self.run/'upstream'))

    def test_moved_complete_package_is_portable(self):
        moved=self.base/'moved'; shutil.move(self.run,moved); w.load(moved,current=True)

    def test_source_tampering_blocks(self):
        (self.run/'upstream/discovery-report.md').chmod(0o600)
        (self.run/'upstream/discovery-report.md').write_text('changed')
        with self.assertRaisesRegex(ValueError,'Upstream snapshot'): w.load(self.run,current=True)

    def test_missing_context_blocks(self):
        (self.run/'upstream/context/company-profile.md').unlink()
        with self.assertRaises(ValueError): w.load(self.run,current=True)

    def test_source_identity_tampering_blocks(self):
        m=self.manifest();m['company_id']='another'; w.save_manifest(self.run,m)
        with self.assertRaisesRegex(ValueError,'identity'): w.load(self.run,current=True)

    def test_stale_upstream_is_rejected_at_init(self):
        src=self.base/'bad-source';shutil.copytree(self.run/'upstream',src)
        (src/'discovery-report.md').chmod(0o600)
        (src/'discovery-report.md').write_text('stale report')
        with self.assertRaises(ValueError):
            w.init(Args(source=src,run=self.base/'new',run_id='bad',scope='Test',mode='workshop',max_actions=3))
        self.assertFalse((self.base/'new').exists())

    def test_no_observations_returns_explicit_blocked_result(self):
        src=self.base/'no-observations'
        result=subprocess.run([sys.executable,str(ROOT/'scripts/discovery_intelligence.py'),'init',
            '--context',str(ROOT/'examples/revisions/approved'),'--prompts',str(ROOT/'examples/discovery/worked/buyer-prompts.csv'),
            '--run',str(src),'--run-id','synthetic-empty','--scope','Synthetic empty input','--synthetic'],capture_output=True,text=True)
        self.assertEqual(0,result.returncode,result.stderr)
        dest=self.base/'empty-execution'
        w.init(Args(source=src,run=dest,run_id='blocked',scope='Test',mode='workshop',max_actions=3))
        m,*_=w.load(dest,current=True)
        self.assertEqual('blocked',m['stage_status'])
        self.assertIn('BLOCKED',(dest/'execution-brief.md').read_text())

    def test_workshop_caps_actions(self):
        m=self.manifest();m.update(mode='workshop',max_actions=3);w.save_manifest(self.run,m)
        with self.assertRaisesRegex(ValueError,'Action count'): w.prepare(self.run)

    def test_workshop_example_runs_and_has_no_forced_pitch(self):
        dest=self.base/'workshop'; build(dest,mode='workshop')
        m,*_=w.load(dest,current=True)
        self.assertEqual(3,len(m['actions']))
        self.assertEqual('awaiting-decision',m['actions']['A001']['decision_state'])
        self.assertEqual(2,m['actions']['A001']['revision'])

    def test_zero_selected_actions_does_not_invent_opportunity(self):
        dest=self.base/'empty'
        w.init(Args(source=self.run/'upstream',run=dest,run_id='none',scope='No qualified opportunity',mode='workshop',max_actions=3))
        m,*_=w.load(dest,current=True)
        self.assertEqual({},m['actions'])
        self.assertIn('No actions selected',(dest/'execution-brief.md').read_text())

    def test_wrong_ids_rejected(self):
        for key in ['context_claim_ids','prompt_ids','observation_ids','finding_ids','opportunity_ids','supplemental_evidence_ids']:
            rows=self.rows()
            with self.subTest(key=key): self.fail_prepare(**{key:'Z999'})
            self.write(rows)

    def test_observation_prompt_mismatch(self): self.fail_prepare(prompt_ids='P008')
    def test_uninspected_verified_copy_rejected(self): self.fail_prepare(supplemental_evidence_ids='X003')
    def test_unverified_cannot_be_verified_copy(self): self.fail_prepare(evidence_status='unverified')
    def test_conflicting_context_copy_rejected(self): self.fail_prepare(context_claim_ids='C007')
    def test_unknown_context_copy_rejected(self): self.fail_prepare(context_claim_ids='C006')
    def test_verified_copy_requires_exact_target(self): self.fail_prepare(target_locator='https://other.example/page')
    def test_conditional_copy_preserves_disputed_claim(self):
        self.change(context_claim_ids='C007',claim_mode='conditional-copy',evidence_status='conditional')
        w.prepare(self.run);w.load(self.run,current=True)

    def test_pitch_requires_eligibility_and_channel(self):
        original=self.rows()
        for changes in ({'submission_channel':''},{'eligibility_evidence_ids':''},{'submission_channel':'https://invented.example/form'}):
            rows=self.rows(); rows[3].update(changes);self.write(rows)
            with self.assertRaises(ValueError): w.prepare(self.run)
            self.write(original)

    def test_missing_actual_asset_rejected(self): self.fail_prepare(artifact_ref='assets/nonexistent.md')
    def test_escape_path_rejected(self): self.fail_prepare(artifact_ref='assets/../../secret.md')
    def test_symlink_asset_rejected(self):
        (self.run/'assets/link.md').symlink_to(self.run/'assets/A001-page-change.md')
        self.fail_prepare(artifact_ref='assets/link.md')
    def test_incomplete_asset_rejected(self):
        (self.run/'assets/A001-page-change.md').write_text('Generic recommendation')
        with self.assertRaises(ValueError): w.prepare(self.run)
    def test_dependency_cycle_rejected(self):
        rows=self.rows();rows[0]['dependencies']='A002';rows[1]['dependencies']='A001';self.write(rows)
        with self.assertRaisesRegex(ValueError,'Cyclic'): w.prepare(self.run)

    def test_unchanged_prepare_preserves_action_revision(self):
        w.prepare(self.run);self.assertEqual(1,self.manifest()['actions']['A001']['revision'])

    def test_approval_is_version_bound_and_revision_resets(self):
        self.approve();before=(self.run/'decisions.jsonl').read_bytes()
        self.assertEqual('approved',self.manifest()['actions']['A001']['decision_state'])
        with (self.run/'assets/A001-page-change.md').open('a') as f:f.write('\nNew scoped change.\n')
        with self.assertRaises(ValueError): w.load(self.run,current=True)
        w.prepare(self.run)
        self.assertEqual(before,(self.run/'decisions.jsonl').read_bytes())
        self.assertEqual('awaiting-decision',self.manifest()['actions']['A001']['decision_state'])
        self.assertEqual(2,self.manifest()['actions']['A001']['revision'])
        self.assertEqual('not-executed',self.manifest()['actions']['A001']['execution_status'])

    def test_changed_dependency_resets_dependent_approval(self):
        rows=self.rows();rows[1]['dependencies']='A001';self.write(rows);w.prepare(self.run)
        self.approve('A002')
        with (self.run/'assets/A001-page-change.md').open('a') as f:f.write('\nChanged prerequisite.\n')
        w.prepare(self.run)
        self.assertEqual('awaiting-decision',self.manifest()['actions']['A002']['decision_state'])

    def test_stale_decision_fingerprint_rejected(self):
        with self.assertRaises(ValueError): self.approve(fingerprint='0'*64)
        self.assertEqual(b'',(self.run/'decisions.jsonl').read_bytes())
    def test_approval_of_blocked_action_rejected(self):
        with self.assertRaises(ValueError): self.approve('A003')
    def test_decision_needs_attribution(self):
        with self.assertRaises(ValueError): self.approve(authority='')
    def test_decision_append_history_and_latest_state(self):
        self.approve();first=(self.run/'decisions.jsonl').read_bytes();self.approve(decision='defer')
        self.assertTrue((self.run/'decisions.jsonl').read_bytes().startswith(first))
        self.assertEqual('deferred',self.manifest()['actions']['A001']['decision_state'])
    def test_synthetic_reviewer_forbidden_on_real_run(self):
        data=list(w.load(self.run,current=True));data[0]={**data[0],'synthetic':False}
        with patch.object(w,'load',return_value=tuple(data)):
            with self.assertRaisesRegex(ValueError,'synthetic'): self.approve()
    def test_decision_log_tampering_rejected(self):
        self.approve();(self.run/'decisions.jsonl').write_text('')
        with self.assertRaises(ValueError): w.load(self.run,current=True)
    def test_history_tampering_rejected(self):
        (self.run/'history/A001-r001/assets/A001-page-change.md').chmod(0o600)
        (self.run/'history/A001-r001/assets/A001-page-change.md').write_text('Changed old revision')
        with self.assertRaisesRegex(ValueError,'Integrity'): w.load(self.run,current=True)
    def test_no_forged_manifest_approval(self):
        m=self.manifest();m['actions']['A001']['decision_state']='approved';w.save_manifest(self.run,m)
        with self.assertRaisesRegex(ValueError,'Manifest state'):w.load(self.run,current=True)
    def test_external_execution_state_forbidden(self): self.fail_prepare(execution_status='published')
    def test_paid_budget_forbidden(self):
        m=self.manifest();m['budget_usd']=1;w.save_manifest(self.run,m)
        with self.assertRaisesRegex(ValueError,'zero budget'):w.load(self.run,current=True)
    def test_historical_actions_cannot_disappear(self):
        self.write(self.rows()[1:])
        with self.assertRaisesRegex(ValueError,'remove historical'):w.prepare(self.run)

    def evidence(self,**changes):
        r=w.read_json(ROOT/'examples/execution/input/evidence/X001.json');r['evidence_id']='X004';r.update(changes)
        p=self.base/'evidence.json';p.write_text(json.dumps(r))
        return Args(run=self.run,record=p,file=ROOT/'examples/execution/input/evidence/X001.txt')
    def test_supplied_evidence_requires_attribution_and_rolls_back(self):
        before=(self.run/'evidence-register.csv').read_bytes()
        with self.assertRaises(ValueError):w.register_evidence(self.evidence(attribution=''))
        self.assertEqual(before,(self.run/'evidence-register.csv').read_bytes())
        self.assertFalse((self.run/'evidence/X004.txt').exists())
    def test_blocked_evidence_cannot_contain_page_facts(self):
        with self.assertRaises(ValueError):w.register_evidence(self.evidence(access_status='blocked'))
    def test_excerpt_must_be_in_snapshot(self):
        with self.assertRaises(ValueError):w.register_evidence(self.evidence(evidence_excerpt='Invented sentence'))
    def test_evidence_ids_immutable(self):
        with self.assertRaises(ValueError):w.register_evidence(self.evidence(evidence_id='X001'))
    def test_evidence_snapshot_tampering_rejected(self):
        (self.run/'evidence/X001.txt').chmod(0o600)
        (self.run/'evidence/X001.txt').write_text('Changed')
        with self.assertRaisesRegex(ValueError,'snapshot changed'):w.load(self.run,current=True)
    def test_brief_is_bounded_and_escaped(self):
        self.change(title='<script>alert(1)</script>');w.prepare(self.run)
        self.assertLessEqual(len((self.run/'execution-brief.md').read_text().split()),550)
        page=(self.run/'execution-brief.html').read_text()
        self.assertNotIn('<script>',page);self.assertIn('&lt;script&gt;',page)
        self.assertIn('Next check:',page);self.assertIn('Evidence:',page)
    def test_stale_brief_and_missing_output_refs_rejected(self):
        (self.run/'execution-brief.md').write_text('Not current')
        with self.assertRaises(ValueError):w.load(self.run,current=True)
        w.report(self.run);m=self.manifest();m['outputs']={};w.save_manifest(self.run,m)
        with self.assertRaises(ValueError):w.load(self.run,current=True)
    def test_single_writer_lock(self):
        with w.run_lock(self.run):
            with self.assertRaises(ValueError):w.prepare(self.run)
    def test_cli_errors_are_structured_blocked_results(self):
        result=subprocess.run([sys.executable,str(ROOT/'scripts/discovery_execution.py'),'validate','--run',str(self.base/'absent')],capture_output=True,text=True)
        self.assertEqual(1,result.returncode)
        self.assertEqual('blocked',json.loads(result.stderr)['status'])
        self.assertNotIn('Traceback',result.stderr)

if __name__=='__main__': unittest.main()

class ExecutionPackagingTests(unittest.TestCase):
    def test_chat_bundle_is_complete_and_current(self):
        import build_execution_chat_bundle as bundle
        self.assertEqual(bundle.build_bundle(),(ROOT/bundle.DESTINATION).read_text())
        for source in bundle.SOURCES:
            self.assertIn(f'BEGIN FILE: {source.as_posix()}',bundle.build_bundle())
    def test_templates_match_exact_contract(self):
        assets=ROOT/'skills/discovery-execution/assets'
        self.assertEqual([],w.read_csv(assets/'action-plan.csv',w.ACTION_COLUMNS))
        self.assertEqual([],w.read_csv(assets/'evidence-register.csv',w.EVIDENCE_COLUMNS))
        self.assertEqual(set(w.EVIDENCE_COLUMNS),set(w.read_json(assets/'evidence-record.json')))
    def test_skill_links_resolve(self):
        import re
        root=ROOT/'skills/discovery-execution'
        for p in root.rglob('*.md'):
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
                if '://' not in link:
                    self.assertTrue((p.parent/link).resolve().exists(),str(p)+' '+link)
    def test_helper_has_no_execution_or_network_command(self):
        commands=w.parser()._subparsers._group_actions[0].choices
        self.assertEqual({'init','evidence','prepare','report','validate','decide'},set(commands))
        import ast
        tree=ast.parse((ROOT/'scripts/discovery_execution.py').read_text())
        modules={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}
        modules.update(a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names)
        self.assertFalse(modules & {'subprocess','socket','requests','http.client','urllib.request'})
