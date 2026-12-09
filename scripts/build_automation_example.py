#!/usr/bin/env python3
"""Offline synthetic orchestration lifecycle; never uses real approvals or providers."""
import argparse
from datetime import datetime,timezone,timedelta
import json
from pathlib import Path
import shutil
from types import SimpleNamespace as Args
import discovery_automation as a
import discovery_execution as w2
from build_execution_example import build as build_w2

ROOT=Path(__file__).resolve().parents[1]


def policy_for(w1,*,synthetic=True):
    m,_,prompts,obs,_,_=a.comparison.read(w1)
    settings=[{k:o.get(k) for k in a.comparison.REQUEST_FIELDS} for o in obs]
    distinct=[]
    for item in settings:
        if item not in distinct:distinct.append(item)
    return {'schema_version':'1.0','version':1,'company_id':m['company_id'],'synthetic':synthetic,
       'context':{'schema_version':'0.1','profile_version':m['profile_version'],'canonical_domain':m['canonical_domain'],'profile_sha256':a.digest((w1/'context/company-profile.md').read_bytes())},
       'scope':m['scope'],'mode':'workshop','commercial_scope':{'product':prompts[0]['product'],'icp':prompts[0]['persona'],'market':prompts[0]['target_market'],'language':prompts[0]['language'],'conversion':'Evaluate a first working fictional handoff'},
       'core_prompts':[{'prompt_id':x['prompt_id'],'text_sha256':a.digest(x['exact_prompt'].encode()),'prompt_class':x['prompt_class']} for x in prompts],
       'collection_settings':distinct,'cadence':{'enabled':False,'timezone':'UTC','schedule':None,'authorization_ref':None},
       'authorization':{'accepted_by':'Fictional reviewer' if synthetic else 'MISSING actual owner reference','accepted_at':a.now(),'reference':'Synthetic acceptance for offline lifecycle tests only' if synthetic else 'MISSING actual authority',
           'valid_until':None,'revoked':False,'live_collection':False,'per_cycle_usd':0,'period_limit_usd':0,'period_start':None,'period_end':None},
       'paused':False,'delivery':{'method':'private-file','external_enabled':False},'external_execution_enabled':False,'synthetic_local_execution_enabled':synthetic,
       'failure_policy':{'automatic_paid_retries':False,'provider_substitution':False,'credit_purchase':False}}


def run_job(workspace,job,*,instructions=None,completion=None,resume=False,stop_after=None):
    folder=workspace.parent/'requests';folder.mkdir(exist_ok=True)
    path=folder/(job['trigger_id']+'.json');path.write_text(json.dumps(job,indent=2)+'\n')
    ip=folder/(job['trigger_id']+'-instructions.json') if instructions is not None else None
    if ip:ip.write_text(json.dumps(instructions,indent=2)+'\n')
    cp=folder/(job['trigger_id']+'-completion.json') if completion is not None else None
    if cp:cp.write_text(json.dumps(completion,indent=2)+'\n')
    return a.run(Args(workspace=workspace,job=path,instructions=ip,completion=cp,resume=resume,stop_after=stop_after))


def instruction(action,iid,kind='decision',**extra):
    return {'instruction_id':iid,'kind':kind,'action_key':action['action_key'],'binding':a.binding(action),
        'reviewer':'Fictional founder','reviewer_role':'synthetic-reviewer','authority':'Synthetic lifecycle test only; no real authorization',
        'notes':'Fictional fixture decision, clearly synthetic.','synthetic':True,'at':a.now(),**extra}


def prior_fixture(base, source):
    """Fictional prior draws: comparable, replayed, changed question and failed answer."""
    w=w2.upstream; dest=base/'prior-w1'; inputs=base/'prior-inputs';inputs.mkdir()
    prompts=w.read_csv(source/'buyer-prompts.csv',w.PROMPT_COLUMNS)
    for prompt in prompts:
        if prompt['prompt_id']=='P002':
            prompt.update(prompt_id='P009',exact_prompt='How can a UK onboarding operations lead assign the next handoff owner?')
    pp=inputs/'buyer-prompts.csv';pp.write_bytes(w.csv_bytes(w.PROMPT_COLUMNS,prompts))
    m=w.read_json(source/'run-manifest.json')
    w.init_run(Args(context=source/'context',prompts=pp,run=dest,run_id='synthetic-prior-001',scope=m['scope'],exploratory=True,synthetic=True,engines=m['engines'],alias=m['aliases']))
    text='I recommend Handoff Harbor for teams that need guided assignment.'
    for oid,name,pid in [('O001','chatgpt','P001'),('O002','gemini','P001'),('O003','manual','P009'),('O004','manual-branded','P008')]:
        raw=w.read_json(ROOT/f'examples/discovery/input/{name}.json')
        if oid=='O001':
            raw['started_at']='2026-12-08T00:00:00Z';raw['finished_at']='2026-12-08T00:00:01Z'
            response=raw['response']['structuredContent'];response['call_id']='synthetic-prior-chatgpt'
            response['body']['result'].update(text=text,markdown=text,sources=[],citationPills=[])
        if oid=='O003':raw['exact_prompt']=next(p['exact_prompt'] for p in prompts if p['prompt_id']==pid)
        if oid=='O004':raw.update(status='failed',text='',markdown='',error='Fictional capture failure',displayed_citations=[])
        capture=inputs/(name+'.json');capture.write_text(json.dumps(raw)+'\n')
        w.import_capture(Args(run=dest,capture=capture,observation_id=oid,prompt_id=pid,repeat_index=1))
    findings=w.read_csv(source/'findings.csv',w.FINDING_COLUMNS)
    findings=[f for f in findings if f['finding_id'] in {'F001','F002','F003','F005'}]
    for f in findings:
        if f['observation_ids']=='O001':f['citation_refs']=''
        if f['finding_id']=='F003':f.update(mention='no',recommendation='no',evidence_excerpt=text,context_claim_ids='',claim_assessment='not-checked',interpretation='Fictional reviewed answer contains no target mention.')
    (dest/'findings.csv').write_bytes(w.csv_bytes(w.FINDING_COLUMNS,findings))
    manifest=w.read_json(dest/'run-manifest.json');manifest['reviewed_observations']=['O001','O002','O003','O004']
    w.replace_file(dest/'run-manifest.json',w.json_bytes(manifest));w.render_report(dest)
    a.comparison.read(dest);return dest


def build(base):
    a.require(not base.exists(),'Example destination must be new');base.mkdir(parents=True)
    source=base/'input-w2';build_w2(source,decisions=False)
    w1=source/'upstream';p=policy_for(w1);policy=base/'policy.json';policy.write_text(json.dumps(p,indent=2)+'\n')
    prior=prior_fixture(base,w1)
    workspace=base/'workspace';a.init(Args(workspace=workspace,policy=policy,w1=w1,w2=source,prior_w1=prior))
    job={'trigger_id':'synthetic-cycle-1','trigger_type':'ad-hoc','data_mode':'synthetic'}
    first=run_job(workspace,job);a.require(first['status']=='complete',str(first))
    s,_=a.load(workspace);actions=a.latest_actions(workspace,s);byid={x['source_action_id']:x for x in actions.values()}
    decisions=[instruction(byid['A001'],'synthetic-approve-A001',decision='approve'),instruction(byid['A002'],'synthetic-defer-A002',decision='defer'),instruction(byid['A003'],'synthetic-reject-A003',decision='reject')]
    auth=instruction(byid['A001'],'synthetic-local-authority',kind='operation-authorization',operation_id='synthetic-copy-001',operation='copy-reviewed-asset',target='sandbox/reviewed-replacement.md',scope='synthetic-local-copy-only',valid_until=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),cost_limit_usd=0)
    resumed=run_job(workspace,job,instructions=[*decisions,auth]);a.require(resumed['status']=='complete',str(resumed))
    before=a.w2.files(workspace);duplicate=run_job(workspace,job,instructions=[*decisions,auth]);a.require(a.w2.files(workspace)==before,'Duplicate resume changed files')
    revised=base/'revised-w2';shutil.copytree(source,revised)
    for aid,name in [('A001','page-change'),('A002','comparison-brief'),('A003','verification-request')]:
        asset=next((revised/'assets').glob(aid+'-*'))
        asset.write_text(asset.read_text()+'\nSynthetic revision: obtain a fresh authorized check before making any factual claim.\n')
    w2.prepare(revised)
    second={**job,'trigger_id':'synthetic-cycle-2'}
    interrupted=run_job(workspace,second,stop_after='compare');a.require(interrupted['status']=='failed','Expected test interruption')
    resumed2=run_job(workspace,second,resume=True,completion={'w2_source':str(revised)});a.require(resumed2['status']=='complete',str(resumed2))
    # Exercise an actual entry-point budget gate; no provider or mock API call occurs.
    state,zero=a.load(workspace);zero['version']+=1
    zero['authorization'].update(live_collection=True,valid_until=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),period_start=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat(),period_end=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),reference='Explicit fictional zero-budget collection-gate test; no paid request authorized')
    policy.write_bytes(a.json_bytes(zero));a.set_policy(workspace,policy)
    quote=workspace/'fictional-price.txt';quote.write_text('Fictional quote only: total USD 0.01; credit USD 1. No provider was queried.')
    plan={'worst_case_usd':.01,'price_balance_check':{'checked_at':a.now(),'evidence_ref':quote.name,'sha256':a.digest(quote.read_bytes()),'providers':zero['collection_settings'],'available_credits_usd':1}}
    blocked=run_job(workspace,{**job,'trigger_id':'synthetic-budget-exhausted','simulate_collection':True,'collection':plan})
    a.require(blocked['status']=='blocked' and 'Cycle budget exhausted' in blocked['gates'],'Expected entry-point budget exhaustion')
    zero['version']+=1;zero['authorization']['live_collection']=False;zero['authorization']['reference']='Fictional zero-spend offline example only'
    policy.write_bytes(a.json_bytes(zero));a.set_policy(workspace,policy)
    quiet={**job,'trigger_id':'synthetic-quiet-cycle','action_mode':'no-new-action','no_new_action_reason':'Same saved observations and existing backlog; no fresh evidence or useful new work.'}
    quiet_result=run_job(workspace,quiet);a.require(quiet_result['status']=='complete',str(quiet_result))
    final=a.validate(workspace)
    (base/'example-results.json').write_text(json.dumps({'synthetic':True,'first':first,'resumed_with_decisions':resumed,'duplicate':duplicate,'interruption':interrupted,'resumed_second':resumed2,'budget_exhaustion':blocked,'quiet_cycle':quiet_result,'validation':final,'local_result':'Actual bytes copied and verified in synthetic sandbox only; no product benchmark or external operation.'},indent=2)+'\n')
    return base

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args();print(build(args.output))
