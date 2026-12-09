"""Critical Workflow 3 gates, entirely synthetic and offline."""
import copy
from datetime import datetime,timezone,timedelta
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
import discovery_automation as a
import discovery_comparison as comp
import discovery_trigger as trigger
from build_automation_example import policy_for,run_job,instruction,prior_fixture,build
from build_execution_example import build as build_w2

class AutomationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='synthetic-w3-');self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.source=self.base/'source';build_w2(self.source,decisions=False)
        self.w1=self.source/'upstream';self.root=self.base/'workspace';self.policy=policy_for(self.w1)
        self.pp=self.base/'policy.json';self.pp.write_bytes(a.json_bytes(self.policy))
        a.init(Args(workspace=self.root,policy=self.pp,w1=self.w1,w2=self.source,prior_w1=self.w1))
        self.job={'trigger_id':'test-cycle','trigger_type':'ad-hoc','data_mode':'synthetic'}
    def run_cycle(self,**kwargs):return run_job(self.root,self.job,**kwargs)
    def actions(self):return {x['source_action_id']:x for x in a.latest_actions(self.root,a.load(self.root)[0]).values()}
    def started(self):
        r=self.run_cycle();self.assertEqual('complete',r['status'],r);return self.actions()
    def set_policy(self,**changes):
        s,p=a.load(self.root);p.update(changes);p['version']+=1;self.pp.write_bytes(a.json_bytes(p));a.set_policy(self.root,self.pp);return p
    def auth(self,act,**changes):
        d=dict(operation_id='copy-one',operation='copy-reviewed-asset',target='sandbox/copied.md',scope='synthetic-local-copy-only',valid_until=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),cost_limit_usd=0)
        d.update(changes);return instruction(act,'authorize-'+d['operation_id'],'operation-authorization',**d)
    def budget_policy(self,cycle=.02,period=.03):
        s,p=a.load(self.root);auth=p['authorization'];now=datetime.now(timezone.utc)
        auth.update(live_collection=True,valid_until=(now+timedelta(days=1)).isoformat(),period_start=(now-timedelta(hours=1)).isoformat(),period_end=(now+timedelta(days=1)).isoformat(),per_cycle_usd=cycle,period_limit_usd=period)
        self.set_policy(authorization=auth);s,p=a.load(self.root)
        evidence=self.root/'synthetic-pricing.txt';evidence.write_text('Fictional provider price and balance; no real quote.')
        plan={'worst_case_usd':.02,'price_balance_check':{'checked_at':a.now(),'evidence_ref':evidence.name,'sha256':a.digest(evidence.read_bytes()),'providers':p['collection_settings'],'available_credits_usd':1}}
        return s,p,plan
    def test_bootstrap_and_exact_duplicate_trigger(self):
        self.started();before=a.w2.files(self.root);r=self.run_cycle()
        self.assertTrue(r['cached']);self.assertEqual(before,a.w2.files(self.root));self.assertEqual(0,a.validate(self.root)['budget']['actual_usd'])
    def test_complete_package_moves_and_validates(self):
        self.started();dest=self.base/'moved';shutil.move(self.root,dest);self.assertEqual('PASS',a.validate(dest)['validation'])
    def test_source_tamper_blocks(self):
        s,_=a.load(self.root);f=self.root/s['baseline']['w1']/'findings.csv';f.chmod(0o600);f.write_text('tampered')
        with self.assertRaises(ValueError):a.validate(self.root)
    def test_ledger_tamper_blocks(self):
        self.started();(self.root/'action-ledger.jsonl').write_text('[]\n')
        with self.assertRaises(ValueError):a.validate(self.root)
    def test_policy_uncontrolled_edit_blocks(self):
        (self.root/'automation-policy.json').write_text('{}')
        with self.assertRaises((ValueError,KeyError)):a.validate(self.root)
    def test_wrong_context_identity_rejected(self):
        p=copy.deepcopy(self.policy);p['context']['profile_sha256']='0'*64;self.pp.write_bytes(a.json_bytes(p))
        with self.assertRaises(ValueError):a.init(Args(workspace=self.base/'bad',policy=self.pp,w1=self.w1,w2=self.source,prior_w1=None))
        self.assertFalse((self.base/'bad').exists())
    def test_pause_and_revocation_stop(self):
        self.set_policy(paused=True);self.assertEqual('blocked',self.run_cycle()['status'])
        p=self.set_policy(paused=False);p['authorization']['revoked']=True;self.set_policy(authorization=p['authorization'])
        self.assertEqual('blocked',self.run_cycle(resume=True)['status'])
    def test_material_scope_change_requires_new_baseline(self):
        with self.assertRaisesRegex(ValueError,'new documented baseline'):self.set_policy(scope='Different ICP')
    def test_scheduled_disabled(self):
        self.job['trigger_type']='scheduled';r=self.run_cycle();self.assertEqual('blocked',r['status']);self.assertIn('disabled',r['gates'][0])
    def test_failure_restart_skips_completed_stages(self):
        r=self.run_cycle(stop_after='compare');self.assertEqual('failed',r['status'])
        c=a.read_json(self.root/'cycles'/r['cycle_id']/'manifest.json');before=copy.deepcopy(c['checkpoints'])
        self.assertTrue(self.run_cycle()['cached']);self.assertEqual('complete',self.run_cycle(resume=True)['status'])
        c=a.read_json(self.root/'cycles'/r['cycle_id']/'manifest.json');self.assertEqual(before,{k:c['checkpoints'][k] for k in before})
    def test_same_trigger_changed_input_rejected(self):
        self.started();self.job['action_mode']='no-new-action'
        with self.assertRaises(ValueError):self.run_cycle()
    def test_no_new_action_quiet_cycle(self):
        self.started();self.job.update(trigger_id='quiet',action_mode='no-new-action',no_new_action_reason='Same saved evidence; retain backlog.')
        r=self.run_cycle();self.assertEqual('complete',r['status']);self.assertEqual(4,len(self.actions()))
    def test_missing_rationale_blocks_no_new_action(self):
        self.job['action_mode']='no-new-action';self.assertEqual('blocked',self.run_cycle()['status'])
    def test_decision_exact_binding_and_synthetic_identity(self):
        act=self.started()['A001'];d=instruction(act,'bad',decision='approve');d['binding']['fingerprint']='0'*64
        self.assertEqual('blocked',self.run_cycle(instructions=[d])['status'])
        d=instruction(act,'bad-real',decision='approve');d['synthetic']=False
        self.assertEqual('blocked',self.run_cycle(instructions=[d],resume=True)['status'])
    def test_actual_local_copy_verify_and_duplicate_resume(self):
        act=self.started()['A001'];items=[instruction(act,'approve',decision='approve'),self.auth(act)]
        self.assertEqual('complete',self.run_cycle(instructions=items)['status'])
        self.assertEqual('verified-local',self.actions()['A001']['verification_state'])
        self.assertEqual((self.root/act['artifact_ref']).read_bytes(),(self.root/'sandbox/copied.md').read_bytes())
        before=a.w2.files(self.root);self.assertTrue(self.run_cycle(instructions=items)['cached']);self.assertEqual(before,a.w2.files(self.root))
        source_manifest=a.read_json(self.source/'execution-manifest.json');self.assertEqual('not-executed',source_manifest['actions']['A001']['execution_status'])
    def test_resume_completed_decisions_preserves_latest_cycle(self):
        acts=self.started();early=copy.deepcopy(self.job)
        items=[instruction(acts['A001'],'approve',decision='approve'),
               instruction(acts['A002'],'defer',decision='defer'),
               instruction(acts['A003'],'reject',decision='reject'),self.auth(acts['A001'])]
        self.assertEqual('complete',self.run_cycle(instructions=items,resume=True)['status'])
        asset=self.source/'assets/A001-page-change.md'
        asset.write_text(asset.read_text()+'\nRevised synthetic engineering handoff.\n');a.w2.prepare(self.source)
        self.job['trigger_id']='later-revision'
        latest=self.run_cycle(completion={'w2_source':str(self.source)})
        self.assertEqual('complete',latest['status'])
        self.assertEqual('awaiting-decision',self.actions()['A001']['decision_state'])
        before=a.w2.files(self.root)
        self.assertTrue(run_job(self.root,early,instructions=items)['cached'])
        self.assertEqual(before,a.w2.files(self.root))
        # Exercise the documented CLI flag, not just the Python entry point.
        request=self.base/'requests'/early['trigger_id']
        proc=subprocess.run([sys.executable,str(ROOT/'scripts/discovery_automation.py'),'run',
            '--workspace',str(self.root),'--job',str(request.with_suffix('.json')),
            '--instructions',str(request.with_name(request.name+'-instructions.json')),'--resume'],
            capture_output=True,text=True)
        self.assertEqual(0,proc.returncode,proc.stderr)
        returned=json.loads(proc.stdout);state,_=a.load(self.root)
        self.assertEqual((True,latest['cycle_id'],latest['cycle_id']),
            (returned['cached'],state['current_cycle'],state['last_successful_cycle']))
        self.assertEqual(before,a.w2.files(self.root))
        self.assertEqual('PASS',a.validate(self.root)['validation'])
    def test_resume_late_decision_rejected_without_mutation(self):
        act=self.started()['A001'];early=copy.deepcopy(self.job)
        self.job.update(trigger_id='later',action_mode='no-new-action',no_new_action_reason='Retain the existing synthetic backlog.')
        self.assertEqual('complete',self.run_cycle()['status'])
        late=instruction(act,'late-approve',decision='approve');before=a.w2.files(self.root)
        for resume in (False,True):
            with self.subTest(resume=resume),self.assertRaisesRegex(ValueError,'superseded.*current cycle'):
                run_job(self.root,early,instructions=[late],resume=resume)
            self.assertEqual(before,a.w2.files(self.root))
        # The same actual decision may be submitted against the current exact binding.
        self.assertEqual('complete',self.run_cycle(instructions=[late],resume=True)['status'])
        self.assertEqual('approved',self.actions()['A001']['decision_state'])
    def test_resume_new_decision_after_asset_revision(self):
        act=self.started()['A001'];revise=instruction(act,'revise',decision='revise')
        self.assertEqual('complete',self.run_cycle(instructions=[revise],resume=True)['status'])
        asset=self.source/'assets/A001-page-change.md'
        asset.write_text(asset.read_text()+'\nRevised synthetic work.\n');a.w2.prepare(self.source)
        self.job['trigger_id']='new-revision'
        self.assertEqual('complete',self.run_cycle(completion={'w2_source':str(self.source)},resume=True)['status'])
        revised=self.actions()['A001'];self.assertNotEqual(act['fingerprint'],revised['fingerprint'])
        self.assertEqual('awaiting-decision',revised['decision_state'])
        stale=instruction(act,'stale-approve',decision='approve')
        rejected=self.run_cycle(instructions=[stale],resume=True)
        self.assertEqual('blocked',rejected['status']);self.assertIn('Stale action/revision/evidence binding',rejected['gates'][0])
        self.assertEqual('awaiting-decision',self.actions()['A001']['decision_state'])
        approve=instruction(revised,'approve-revision',decision='approve')
        self.assertEqual('complete',self.run_cycle(instructions=[approve],resume=True)['status'])
        self.assertEqual('approved',self.actions()['A001']['decision_state'])
        state,_=a.load(self.root);self.assertEqual(2,len(a.log_rows(self.root,state,'control-events.jsonl')))
        before=a.w2.files(self.root)
        with patch.object(a,'execute_local',side_effect=AssertionError('Completed replay must not execute')):
            self.assertTrue(self.run_cycle(instructions=[approve],resume=True)['cached'])
        self.assertEqual(before,a.w2.files(self.root))
    def test_resume_completed_collection_packet_is_cached(self):
        _,_,plan=self.budget_policy();self.job.update(simulate_collection=True,collection=plan)
        self.assertEqual('awaiting-agent',self.run_cycle()['status'])
        completion={'w1_source':str(self.w1),'actual_treg_cost_usd':.01}
        self.assertEqual('complete',self.run_cycle(completion=completion,resume=True)['status'])
        early=copy.deepcopy(self.job)
        later={'trigger_id':'later-offline','trigger_type':'ad-hoc','data_mode':'synthetic'}
        self.assertEqual('complete',run_job(self.root,later)['status']);before=a.w2.files(self.root)
        with patch.object(a,'reserve',side_effect=AssertionError('No repeated collection')):
            self.assertTrue(run_job(self.root,early,completion=completion,resume=True)['cached'])
        self.assertEqual(before,a.w2.files(self.root))
        self.assertEqual(.01,a.validate(self.root)['budget']['actual_usd'])
    def test_resume_after_interrupted_decision_delivery(self):
        act=self.started()['A001'];items=[instruction(act,'approve',decision='approve'),self.auth(act)]
        with patch.object(a,'render',side_effect=RuntimeError('Synthetic interruption before brief delivery')):
            self.assertEqual('failed',self.run_cycle(instructions=items,resume=True)['status'])
        state,_=a.load(self.root);logs=copy.deepcopy(state['log_hashes'])
        self.assertEqual(3,len(a.log_rows(self.root,state,'execution-receipts.jsonl')))
        self.assertEqual('complete',self.run_cycle(instructions=items,resume=True)['status'])
        self.assertEqual(logs,a.load(self.root)[0]['log_hashes'])
        before=a.w2.files(self.root)
        self.assertTrue(self.run_cycle(instructions=items,resume=True)['cached'])
        self.assertEqual(before,a.w2.files(self.root));a.validate(self.root)
    def test_resume_superseded_interruption_rejected(self):
        self.assertEqual('failed',self.run_cycle(stop_after='compare')['status']);early=copy.deepcopy(self.job)
        self.job['trigger_id']='later-success';self.assertEqual('complete',self.run_cycle()['status'])
        before=a.w2.files(self.root)
        with self.assertRaisesRegex(ValueError,'superseded.*current cycle'):
            run_job(self.root,early,resume=True)
        self.assertEqual(before,a.w2.files(self.root));a.validate(self.root)
    def test_resume_changed_recorded_instruction_rejected_without_mutation(self):
        act=self.started()['A001'];item=instruction(act,'approve',decision='approve')
        self.assertEqual('complete',self.run_cycle(instructions=[item],resume=True)['status'])
        before=a.w2.files(self.root);item['decision']='reject'
        with self.assertRaisesRegex(ValueError,'Instruction ID reused with changed contents'):
            self.run_cycle(instructions=[item],resume=True)
        self.assertEqual(before,a.w2.files(self.root))
    def test_approval_alone_does_not_execute(self):
        act=self.started()['A001'];self.run_cycle(instructions=[instruction(act,'approve',decision='approve')])
        self.assertFalse(list((self.root/'sandbox').iterdir()));self.assertEqual('not-executed',self.actions()['A001']['execution_state'])
    def test_authorization_without_approval_does_not_execute(self):
        act=self.started()['A001'];self.run_cycle(instructions=[self.auth(act)]);self.assertFalse(list((self.root/'sandbox').iterdir()))
    def test_revoked_operation_does_not_execute(self):
        act=self.started()['A001'];revoke=instruction(act,'revoke','revoke-authorization',operation_id='copy-one')
        self.run_cycle(instructions=[self.auth(act),revoke,instruction(act,'approve',decision='approve')]);self.assertFalse(list((self.root/'sandbox').iterdir()))
    def test_expired_operation_does_not_execute(self):
        act=self.started()['A001'];auth=self.auth(act,valid_until=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat())
        self.run_cycle(instructions=[instruction(act,'approve',decision='approve'),auth]);self.assertFalse(list((self.root/'sandbox').iterdir()))
    def test_copy_refuses_overwrite(self):
        act=self.started()['A001'];(self.root/'sandbox/copied.md').write_text('Existing work')
        self.assertEqual('blocked',self.run_cycle(instructions=[instruction(act,'approve',decision='approve'),self.auth(act)])['status'])
        self.assertEqual('Existing work',(self.root/'sandbox/copied.md').read_text())
    def test_copy_refuses_escape_and_symlink(self):
        act=self.started()['A001'];(self.root/'sandbox/link').symlink_to(self.base,target_is_directory=True)
        for target in ['sandbox/../../outside.md','sandbox/link/outside.md']:
            r=self.run_cycle(instructions=[self.auth(act,target=target)],resume=True);self.assertEqual('blocked',r['status'])
    def test_new_operation_cannot_repeat_same_exact_work(self):
        act=self.started()['A001'];self.run_cycle(instructions=[instruction(act,'approve',decision='approve'),self.auth(act)])
        self.run_cycle(instructions=[self.auth(act,operation_id='copy-two',target='sandbox/second.md')])
        self.assertFalse((self.root/'sandbox/second.md').exists())
    def test_actual_local_drift_fails_verification(self):
        act=self.started()['A001'];self.run_cycle(instructions=[instruction(act,'approve',decision='approve'),self.auth(act)])
        (self.root/'sandbox/copied.md').write_text('Changed after check')
        with self.assertRaisesRegex(ValueError,'drifted'):a.validate(self.root)
    def test_changed_asset_resets_approval_and_retains_history(self):
        act=self.started()['A001'];self.run_cycle(instructions=[instruction(act,'approve',decision='approve')])
        asset=self.source/'assets/A001-page-change.md';asset.write_text(asset.read_text()+'\nChanged synthetic scope.\n');a.w2.prepare(self.source)
        self.job['trigger_id']='revision';r=self.run_cycle(completion={'w2_source':str(self.source)});self.assertEqual('complete',r['status'])
        new=self.actions()['A001'];self.assertEqual(act['action_key'],new['action_key']);self.assertEqual('awaiting-decision',new['decision_state']);self.assertNotEqual(act['fingerprint'],new['fingerprint'])
        self.assertTrue(new['requires_new_decision'])
    def test_rejected_duplicate_stays_suppressed_until_attributed_reopen(self):
        act=self.started()['A001'];self.run_cycle(instructions=[instruction(act,'reject',decision='reject')])
        asset=self.source/'assets/A001-page-change.md';asset.write_text(asset.read_text()+'\nChanged candidate.\n');a.w2.prepare(self.source)
        self.job['trigger_id']='changed';self.run_cycle(completion={'w2_source':str(self.source)})
        current=self.actions()['A001'];self.assertEqual('rejected',current['decision_state']);self.assertIn('candidate',current)
        s,_=a.load(self.root);ref=current['candidate']['source_ref'];self.job.update(trigger_id='reopen',w2_ref=ref,action_mappings={'A001':{'reopen':{'reviewer':'Fictional owner','authority':'Synthetic only','reason':'Review new evidence','at':a.now()}}})
        self.assertEqual('complete',self.run_cycle()['status']);self.assertEqual('awaiting-decision',self.actions()['A001']['decision_state'])
    def test_unchanged_rejected_work_can_be_explicitly_reopened(self):
        act=self.started()['A001'];self.run_cycle(instructions=[instruction(act,'reject',decision='reject')])
        self.job.update(trigger_id='reopen',action_mappings={'A001':{'reopen':{'reviewer':'Fictional owner','authority':'Synthetic only','reason':'Reconsider','at':a.now()}}})
        self.assertEqual('complete',self.run_cycle()['status']);self.assertEqual('awaiting-decision',self.actions()['A001']['decision_state'])
    def test_semantic_mapping_requires_rationale(self):
        act=self.started()['A001'];self.job.update(trigger_id='semantic',action_mappings={'A001':{'same_as':act['action_key']}})
        self.assertEqual('blocked',self.run_cycle()['status'])
    def test_manual_receipt_is_unverified_and_has_exact_evidence(self):
        act=self.started()['A001'];ev=self.base/'receipt.txt';ev.write_text('Fictional owner reports this exact page changed.')
        d=instruction(act,'manual','manual-receipt',target=act['target'],evidence_file=str(ev),excerpt=ev.read_text(),actual_cost_usd=0)
        self.assertEqual('complete',self.run_cycle(instructions=[d])['status']);self.assertEqual('unknown',self.actions()['A001']['verification_state'])
        d=instruction(act,'verify','manual-verification',target=act['target'],evidence_file=str(ev),excerpt=ev.read_text(),execution_receipt_id='manual',verification_method='supplied-evidence',acceptance_checks=['Fictional stated page check'],actual_cost_usd=0)
        self.assertEqual('complete',self.run_cycle(instructions=[d])['status']);self.assertEqual('operator-verified',self.actions()['A001']['verification_state']);a.validate(self.root)
    def test_budget_missing_authority_stops_before_observe(self):
        self.job['simulate_collection']=True;self.job['collection']={};r=self.run_cycle();self.assertEqual('blocked',r['status']);self.assertIn('authorization',r['gates'][0])
    def test_budget_cycle_and_period_include_inflight(self):
        s,p,plan=self.budget_policy();a.reserve(self.root,s,p,{'cycle_id':'one'},plan)
        for cid,amount in [('over-cycle',.021),('over-period',.02)]:
            with self.assertRaises(ValueError):a.reserve(self.root,s,p,{'cycle_id':cid},{**plan,'worst_case_usd':amount})
        self.assertEqual(.02,a.budget_summary(self.root,s)['reserved_usd'])
    def test_budget_existing_balance_includes_reservations(self):
        s,p,plan=self.budget_policy(period=1);plan['price_balance_check']['available_credits_usd']=.03;a.reserve(self.root,s,p,{'cycle_id':'one'},plan)
        with self.assertRaisesRegex(ValueError,'in-flight'):a.reserve(self.root,s,p,{'cycle_id':'two'},plan)
    def test_expired_authority_stale_price_and_provider_substitution(self):
        s,p,plan=self.budget_policy()
        for change in ['expired','old-price','provider']:
            pp=copy.deepcopy(p);pl=copy.deepcopy(plan)
            if change=='expired':pp['authorization']['valid_until']='2000-01-01T00:00:00Z'
            elif change=='old-price':pl['price_balance_check']['checked_at']='2000-01-01T00:00:00Z'
            else:pl['price_balance_check']['providers']=[]
            with self.subTest(change=change),self.assertRaises(ValueError):a.reserve(self.root,s,pp,{'cycle_id':change},pl)
    def test_unknown_cost_blocks_and_actual_reconciliation_does_not_recollect(self):
        s,p,plan=self.budget_policy();c={'cycle_id':'one'};a.reserve(self.root,s,p,c,plan)
        with self.assertRaises(ValueError):a.settle(self.root,s,p,c,None)
        with self.assertRaisesRegex(ValueError,'Unknown'):a.reserve(self.root,s,p,{'cycle_id':'two'},plan)
        ev=self.base/'billing.txt';ev.write_text('Synthetic actual charge is USD 0.01')
        item={'instruction_id':'bill-one','operation_id':'one-collection','reviewer':'Fictional operator','authority':'Synthetic test','notes':'No provider call','synthetic':True,'at':a.now(),'actual_usd':.01,'evidence_file':str(ev),'excerpt':ev.read_text()}
        path=self.base/'billing.json';path.write_bytes(a.json_bytes(item));a.reconcile_cost(self.root,path)
        s,p=a.load(self.root);a.settle(self.root,s,p,c,.01);self.assertFalse(a.budget_summary(self.root,s)['unknown_charge']);self.assertEqual(.01,a.budget_summary(self.root,s)['actual_usd']);a.validate(self.root)
    def test_overrun_records_actual_and_blocks_further_calls(self):
        s,p,plan=self.budget_policy(period=1);c={'cycle_id':'one'};a.reserve(self.root,s,p,c,plan)
        with self.assertRaises(ValueError):a.settle(self.root,s,p,c,.03)
        self.assertEqual(.03,a.budget_summary(self.root,s)['actual_usd']);self.assertTrue(a.budget_summary(self.root,s)['unknown_charge'])
    def test_collection_stage_awaits_agent_then_resumes_once(self):
        _,_,plan=self.budget_policy();self.job.update(simulate_collection=True,collection=plan)
        self.assertEqual('awaiting-agent',self.run_cycle()['status'])
        r=self.run_cycle(completion={'w1_source':str(self.w1),'actual_treg_cost_usd':.01});self.assertEqual('complete',r['status']);self.assertEqual(.01,a.validate(self.root)['budget']['actual_usd'])
        self.assertTrue(self.run_cycle()['cached'])
    def test_price_evidence_integrity_survives_reservation(self):
        s,p,plan=self.budget_policy();a.reserve(self.root,s,p,{'cycle_id':'one'},plan)
        (self.root/'synthetic-pricing.txt').write_text('Changed quote')
        with self.assertRaises(ValueError):a.validate(self.root)
    def test_already_captured_completion_does_not_requote_or_recollect(self):
        _,_,plan=self.budget_policy();self.job.update(simulate_collection=True,collection=plan)
        self.assertEqual('awaiting-agent',self.run_cycle()['status'])
        with patch.object(a,'reserve',side_effect=AssertionError('Already reserved result must not authorize a new call')):
            r=self.run_cycle(completion={'w1_source':str(self.w1),'actual_treg_cost_usd':.01})
        self.assertEqual('complete',r['status'])

    def test_settings_conflict_blocks_before_collection(self):
        s,p=a.load(self.root);p['collection_settings'][0]['requested_geography']='ZZ'
        # New bootstrap may declare wrong settings, but preflight must detect mismatch.
        p['version']=1;self.pp.write_bytes(a.json_bytes(p));root=self.base/'settings';a.init(Args(workspace=root,policy=self.pp,w1=self.w1,w2=self.source,prior_w1=None))
        self.assertEqual('blocked',run_job(root,self.job)['status'])
    def test_single_writer_is_fail_closed(self):
        (self.root/'.write.lock').write_text('')
        with self.assertRaisesRegex(ValueError,'another writer'):self.run_cycle()
    def test_brief_is_bounded_and_separates_states(self):
        self.started();text=(self.root/'recurring-brief.md').read_text();self.assertLessEqual(len(text.split()),550);self.assertIn('Approval is not implementation',text);self.assertIn('Remaining cycle/period allowances',text)
    def test_trigger_plan_and_offline_execution(self):
        config={'schema_version':'1.0','workspace':str(self.root),'synthetic':True,'accepted_by':'Synthetic operator','authorization_ref':'Offline fixture only','runner':{'kind':'offline-test','timeout_seconds':30}}
        self.job['trigger_type']='timer-smoke';planned=trigger.trigger(config,self.job);self.assertEqual('plan-only',planned['status'])
        actual=trigger.trigger(config,self.job,execute=True);self.assertEqual('runner-returned',actual['status']);self.assertEqual('cached',trigger.trigger(config,self.job,execute=True)['status'])
    def test_full_example_changed_deferred_rejected_and_verified_history(self):
        dest=self.base/'full';build(dest);s,_=a.load(dest/'workspace');events=a.log_rows(dest/'workspace',s,'action-ledger.jsonl')
        kinds={e['event'] for e in events};self.assertTrue({'new','actual-synthetic-local-verification','changed-review-required','suppressed-candidate'}<=kinds)
        self.assertEqual(4,len(s['cycles']))
        self.assertEqual('blocked',a.read_json(dest/'example-results.json')['budget_exhaustion']['status'])

    def test_unchanged_revision_retains_approval_on_new_cycle(self):
        act=self.started()['A001'];self.run_cycle(instructions=[instruction(act,'approve',decision='approve')])
        before=a.read_json(self.root/'automation-state.json')['log_hashes']['action-ledger.jsonl']
        self.job['trigger_id']='unchanged-cycle';self.assertEqual('complete',self.run_cycle()['status'])
        self.assertEqual('approved',self.actions()['A001']['decision_state'])
        self.assertEqual(before,a.read_json(self.root/'automation-state.json')['log_hashes']['action-ledger.jsonl'])
    def test_conditional_asset_never_enters_local_executor(self):
        act=self.started()['A002'];self.run_cycle(instructions=[instruction(act,'approve',decision='approve'),self.auth(act)])
        self.assertFalse((self.root/'sandbox/copied.md').exists());self.assertEqual('not-executed',self.actions()['A002']['execution_state'])
    def test_dependency_requires_verified_completion_not_approval(self):
        self.started();rows=a.w2.read_csv(self.source/'action-plan.csv',a.w2.ACTION_COLUMNS);rows[0]['dependencies']='A002'
        (self.source/'action-plan.csv').write_bytes(a.w2.csv_bytes(a.w2.ACTION_COLUMNS,rows));a.w2.prepare(self.source)
        self.job['trigger_id']='dependency';self.run_cycle(completion={'w2_source':str(self.source)});acts=self.actions()
        r=self.run_cycle(instructions=[instruction(acts['A002'],'approve-dep',decision='approve'),instruction(acts['A001'],'approve-main',decision='approve'),self.auth(acts['A001'])])
        self.assertEqual('complete',r['status']);self.assertFalse((self.root/'sandbox/copied.md').exists())
    def test_operation_id_cannot_be_reauthorized(self):
        act=self.started()['A001'];self.run_cycle(instructions=[self.auth(act)])
        d=self.auth(act);d['instruction_id']='different-id';self.assertEqual('blocked',self.run_cycle(instructions=[d])['status'])
    def test_observe_requests_price_plan_before_paid_stage(self):
        self.budget_policy();self.job['simulate_collection']=True
        first=self.run_cycle();self.assertEqual('awaiting-agent',first['status']);self.assertIn('before any paid request',first['jobs'][0]['required'])
        self.assertEqual(0,a.validate(self.root)['budget']['reserved_usd'])
    def test_scheduled_reference_uses_latest_current_and_stable_date(self):
        self.started();s,p=a.load(self.root);cadence=p['cadence'];cadence.update(enabled=True,schedule='Synthetic weekly test only',authorization_ref='Fictional scheduler acceptance');self.set_policy(cadence=cadence)
        config={'schema_version':'1.0','workspace':str(self.root),'synthetic':True,'accepted_by':'Synthetic operator','authorization_ref':'Offline only','runner':{'kind':'offline-test','timeout_seconds':30}}
        r=trigger.trigger(config,self.job,execute=True,scheduled=True);self.assertEqual('runner-returned',r['status'])
        self.assertEqual('cached',trigger.trigger(config,self.job,execute=True,scheduled=True)['status'])
    def test_policy_template_is_not_actual_acceptance(self):
        with self.assertRaises((ValueError,KeyError)):a.policy_check(a.read_json(ROOT/'skills/discovery-automation/assets/automation-policy.json'))
    def test_complete_chat_bundle_parity_and_unique_sources(self):
        import build_automation_chat_bundle as bundle
        self.assertEqual((ROOT/bundle.DESTINATION).read_text(),bundle.build_bundle())
        self.assertEqual(len(bundle.SOURCES),len(set(bundle.SOURCES)))
        for source in bundle.SOURCES:
            self.assertIn((ROOT/source).read_text().rstrip(),bundle.build_bundle())
        self.assertIn('UNSEALED / VALIDATION NOT RUN',bundle.build_bundle())


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='synthetic-comparison-');cls.base=Path(cls.tmp.name);cls.source=cls.base/'w2';build_w2(cls.source,decisions=False);cls.current=cls.source/'upstream';cls.prior=prior_fixture(cls.base,cls.current)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_distinct_replay_changed_and_failed_draws_separated(self):
        r=comp.compare(self.prior,self.current);statuses=[p['status'] for p in r['pairs']];self.assertEqual(['limited','same-observation','not-comparable','not-comparable'],statuses)
        self.assertEqual(1,r['pairs'][0]['observed_mention_delta']);self.assertIn('sources_by_layer',r['pairs'][0]);self.assertEqual(1,sum(x['paired_distinct_successful_assessed'] for x in r['summary']))
    def altered(self,modify):
        prev=copy.deepcopy(comp.read(self.prior));cur=copy.deepcopy(comp.read(self.current));modify(prev,cur)
        with patch.object(comp,'read',side_effect=[cur,prev]):return comp.compare(self.prior,self.current)
    def test_unknown_metadata_is_limited_not_statistical_trend(self):
        r=comp.compare(self.prior,self.current);self.assertTrue(any('Unknown observed model' in s for s in r['pairs'][0]['limitations']))
    def test_known_model_or_requested_settings_difference_excluded(self):
        for field in ['model','requested_geography','surface','request_settings']:
            def change(p,c):p[3][0][field]='before';c[3][0][field]='after'
            self.assertEqual('not-comparable',self.altered(change)['pairs'][0]['status'])
    def test_partial_and_unreviewed_not_absence(self):
        for mode in ['partial','unreviewed']:
            def change(p,c):
                if mode=='partial':c[3][0]['status']='partial'
                else:c[0]['reviewed_observations']=[]
            self.assertEqual('not-comparable',self.altered(change)['pairs'][0]['status'])
    def test_unassessed_target_is_unknown(self):
        def change(p,c):c[4].clear()
        r=self.altered(change);self.assertEqual('unknown',r['pairs'][0]['current_assessment']['mention']);self.assertEqual('not-comparable',r['pairs'][0]['status'])
    def test_changed_scope_needs_review(self):
        def change(p,c):c[0]['scope']='Different narrative scope'
        self.assertEqual('not-comparable',self.altered(change)['pairs'][0]['status'])
    def test_source_layers_never_pooled(self):
        r=comp.compare(self.prior,self.current);layers=r['pairs'][0]['sources_by_layer'];self.assertEqual([],layers['displayed_citations']['new']);self.assertTrue(layers['provider_sources']['new'])
    def test_missing_vendor_classification_is_not_lost_recommendation(self):
        def change(p,c):c[4][:]=[f for f in c[4] if f['brand']!='Handoff Harbor']
        row=self.altered(change)['pairs'][0]
        self.assertEqual([],row['removed_recommended_vendors'])
        self.assertIn('Handoff Harbor',row['classification_gaps']['previously_recommended_now_unassessed'])
    def test_unknown_target_recommendation_is_not_a_change(self):
        def change(p,c):
            for f in c[4]:
                if f['brand']=='Aster Relay':f['recommendation']='unknown'
        self.assertIsNone(self.altered(change)['pairs'][0]['recommendation_changed'])
    def test_reserialized_capture_id_is_not_new_draw(self):
        r=comp.compare(self.prior,self.current);self.assertEqual('same-observation',r['pairs'][1]['status'])

    def test_branded_unbranded_separate_and_baseline_valid(self):
        r=comp.compare(None,self.current);self.assertEqual({'branded','unbranded'},{s['class'] for s in r['summary']});self.assertTrue(all(p['status']=='not-comparable' for p in r['pairs']))

if __name__=='__main__':unittest.main()
