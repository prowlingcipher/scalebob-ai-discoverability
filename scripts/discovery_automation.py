#!/usr/bin/env python3
"""Workflow 3 file coordinator. Agent does research/authoring; no provider or network client."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import report_presentation as presentation
import json
import re
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace as Args
from zoneinfo import ZoneInfo

import discovery_execution as w2
import discovery_comparison as comparison
from discovery_intelligence import (require,read_json,json_bytes,digest,write_new,replace_file,
    private_destination,local_file,identifier,now,run_lock,refs)

VERSION='1.0'
LOGS=('action-ledger.jsonl','budget-log.jsonl','execution-receipts.jsonl','control-events.jsonl')
STAGES=('preflight','observe','compare','act','reconcile','deliver')


def safe(root,rel):
    p=local_file(root,rel)
    require(all(not a.is_symlink() for a in [p,*p.parents] if a.is_relative_to(root)), 'Linked artifact path')
    return p


def stamp(value):
    d=datetime.fromisoformat(value.replace('Z','+00:00'))
    require(d.utcoffset() is not None,'Timestamp requires timezone')
    return d


def money(value):
    require(type(value) in (int,float,str),'Invalid monetary value')
    try:d=Decimal(str(value))
    except ArithmeticError as exc:raise ValueError('Invalid monetary value') from exc
    require(d.is_finite() and d>=0,'Invalid monetary value');return d


def save(root,state): replace_file(root/'automation-state.json',json_bytes(state))


def log_rows(root,state,name):
    raw=(root/name).read_bytes();require(digest(raw)==state['log_hashes'][name],'Changed ledger: '+name)
    rows=[];previous=None
    for line in raw.decode().splitlines():
        row=json.loads(line)
        require(row['sequence']==len(rows)+1 and row['previous_hash']==previous,'Broken event sequence: '+name)
        stamp(row['at']);previous=digest(json_bytes(row));rows.append(row)
    return rows


def append(root,state,name,event):
    rows=log_rows(root,state,name)
    entry={**event,'sequence':len(rows)+1,'at':now(),'previous_hash':digest(json_bytes(rows[-1])) if rows else None}
    with (root/name).open('ab') as f:f.write(json.dumps(entry,ensure_ascii=False,allow_nan=False).encode()+b'\n')
    state['log_hashes'][name]=digest((root/name).read_bytes());save(root,state)
    return entry


def latest_actions(root,state):
    return {e['action_key']:e['record'] for e in log_rows(root,state,'action-ledger.jsonl')}


def policy_check(p):
    require(p['schema_version']==VERSION and type(p['version']) is int and p['version']>0,'Invalid policy version')
    identifier(p['company_id']);require(p['scope'].strip() and p['mode'] in {'workshop','comprehensive'},'Missing scope/mode')
    require(p['context']['schema_version']=='0.1' and p['context']['profile_sha256'] and p['context']['canonical_domain'],'Context identity required')
    require(all(p['commercial_scope'].get(k) for k in ('product','icp','market','language','conversion')),'Explicit commercial scope required; unknowns must be labelled')
    ZoneInfo(p['cadence']['timezone'])
    require(type(p['cadence']['enabled']) is bool and type(p['paused']) is bool,'Boolean policy flags required')
    if p['cadence']['enabled']:require(p['cadence']['schedule'] and p['cadence']['authorization_ref'],'Scheduling requires explicit schedule/authority')
    require(p['delivery']=={'method':'private-file','external_enabled':False},'Only private-file delivery is implemented')
    require(p['external_execution_enabled'] is False,'No real external execution adapter is implemented')
    require(not p['synthetic_local_execution_enabled'] or p['synthetic'],'Synthetic local execution cannot be enabled for real company')
    a=p['authorization'];require(a['accepted_by'] and a['reference'] and not any(str(a[k]).startswith('MISSING') for k in ('accepted_by','reference')),'Actual policy acceptance reference required');stamp(a['accepted_at'])
    for k in ('per_cycle_usd','period_limit_usd'):money(a[k])
    if a['live_collection']:
        require(a['valid_until'] and a['period_start'] and a['period_end'],'Live authorization requires expiry and spend period')
        require(stamp(a['period_start'])<stamp(a['period_end']),'Invalid spend period')
    require(p['core_prompts'] and len({x['prompt_id'] for x in p['core_prompts']})==len(p['core_prompts']),'Core prompt set required')
    require(p['collection_settings'] and p['failure_policy']=={'automatic_paid_retries':False,'provider_substitution':False,'credit_purchase':False},'Explicit fixed collection/failure policy required')
    return p


def check_active(p):
    require(not p['paused'] and not p['authorization']['revoked'],'Policy paused/revoked')
    a=p['authorization']
    if a['valid_until']:require(stamp(a['valid_until'])>=datetime.now(timezone.utc),'Policy authorization expired')


def validate_package(path,kind):
    if kind=='w1':return comparison.read(path)[0]
    require(kind=='w2','Unknown package kind');return w2.load(path,current=True)[0]


def import_package(root,state,source,kind):
    source=Path(source).resolve();require(not source.is_relative_to(root),'Ingest source must be outside workspace; use registered relative ref to reuse')
    hashes=w2.files(source);key=digest(json_bytes({'kind':kind,'files':hashes}))[:20]
    ref='sources/'+kind+'-'+key
    if ref in state['sources']:return ref
    dest=root/ref;dest.parent.mkdir(exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix='.ingest-',dir=dest.parent))
    try:
        for rel in hashes:write_new(temp/rel,safe(source,rel).read_bytes(),readonly=True)
        m=validate_package(temp,kind)
        require(m['company_id']==state['company_id'] and m['synthetic']==state['synthetic'],'Source company/synthetic identity conflict')
        temp.rename(dest)
    finally:
        if temp.exists():shutil.rmtree(temp)
    state['sources'][ref]={'kind':kind,'run_id':m['run_id'],'hashes':hashes}
    if kind=='w2':
        work='working/'+key;shutil.copytree(dest,root/work)
        (root/work/'decisions.jsonl').chmod(0o600)
        state['working'][work]={'source_ref':ref,'hashes':hashes}
        state['sources'][ref]['working_ref']=work
    save(root,state);return ref


def load(root,*,strict=True):
    root=private_destination(root)
    s=read_json(root/'automation-state.json');p=policy_check(read_json(root/'automation-policy.json'))
    require(s['schema_version']==VERSION and p['company_id']==s['company_id'] and p['synthetic']==s['synthetic'],'Automation identity mismatch')
    require(digest((root/'automation-policy.json').read_bytes())==s['policy_sha256'],'Policy changed outside set-policy command')
    for entry in s['policy_history']:w2.check_hashes(root,{entry['ref']:entry['sha256']})
    for ref,data in s['sources'].items():
        require(w2.files(safe(root,ref))==data['hashes'],'Source package changed: '+ref)
        m=validate_package(root/ref,data['kind']);require(m['company_id']==s['company_id'] and m['run_id']==data['run_id'] and m['synthetic']==s['synthetic'],'Source identity changed')
    for ref,data in s['working'].items():
        require(w2.files(safe(root,ref))==data['hashes'],'Working W2 changed outside controlled decision/ingest: '+ref)
        w2.load(root/ref,current=True)
    for name in LOGS:log_rows(root,s,name)
    for cid,meta in s['cycles'].items():
        path=f'cycles/{cid}/manifest.json';w2.check_hashes(root,{path:meta['sha256']})
        c=read_json(root/path);require(c['cycle_id']==cid,'Cycle identity mismatch')
        w2.check_hashes(root,c['artifacts'])
    if strict:w2.check_hashes(root,s['outputs'])
    return s,p


def init(args):
    root=private_destination(args.workspace);require(not root.exists(),'Workspace must be new')
    p=policy_check(read_json(args.policy))
    for source in (args.w1,args.w2,args.prior_w1):
        require(not source or not root.is_relative_to(Path(source).resolve()),'Workspace cannot be inside an input source')
    root.mkdir(parents=True)
    s={'schema_version':VERSION,'company_id':p['company_id'],'synthetic':p['synthetic'],'created_at':now(),
       'policy_sha256':digest(json_bytes(p)),'policy_history':[],'sources':{},'working':{},'cycles':{},'log_hashes':{},'outputs':{},'baseline':{},'current_cycle':None,'last_successful_cycle':None}
    write_new(root/'automation-policy.json',json_bytes(p));write_new(root/'automation-state.json',json_bytes(s))
    for name in LOGS:write_new(root/name,b'');s['log_hashes'][name]=digest(b'')
    for name in ('cycles','decisions','sandbox'): (root/name).mkdir()
    save(root,s)
    try:
        one=import_package(root,s,args.w1,'w1');two=import_package(root,s,args.w2,'w2')
        previous=import_package(root,s,args.prior_w1,'w1') if args.prior_w1 else None
        cm=validate_package(root/one,'w1');em=validate_package(root/two,'w2')
        require(em['source_workflow_1_run_id']==cm['run_id'] and em['source_input_hashes']==s['sources'][one]['hashes'],'W2 must derive from the exact baseline W1')
        require(digest((root/one/'context/company-profile.md').read_bytes())==p['context']['profile_sha256'] and cm['canonical_domain']==p['context']['canonical_domain'] and cm['profile_version']==p['context']['profile_version'],'Policy/context conflict')
        require(p['mode']!='workshop' or cm['exploratory'] or cm['context_status']=='approved','Workshop draft needs explicit exploratory scope')
        s['baseline']={'w1':one,'w2':two,'prior_w1':previous};save(root,s)
        load(root)
    except Exception:
        shutil.rmtree(root);raise
    return {'workspace':str(root),'baseline':s['baseline'],'status':'ready','scheduler_deployed':False}


def set_policy(root,path):
    with run_lock(root):
        s,old=load(root);p=policy_check(read_json(path))
        require(p['version']==old['version']+1,'Policy revision must increment')
        for k in ('company_id','synthetic','context','core_prompts','commercial_scope','scope','collection_settings'):
            require(p[k]==old[k],'Material identity/scope/prompt change requires a new documented baseline: '+k)
        rel=f'policy-history/v{old["version"]}.json';write_new(root/rel,json_bytes(old),readonly=True)
        s['policy_history'].append({'ref':rel,'sha256':digest(json_bytes(old))})
        replace_file(root/'automation-policy.json',json_bytes(p));s['policy_sha256']=digest(json_bytes(p));save(root,s)
    return {'policy_version':p['version'],'paused':p['paused'],'schedule_enabled':p['cadence']['enabled'],'scheduler_deployed':False}


def budget_summary(root,s):
    entries=log_rows(root,s,'budget-log.jsonl');byid={}
    for e in entries:byid[e['operation_id']]=e
    return {'actual_usd':float(sum((money(e['actual_usd']) for e in byid.values() if e['status'] in {'settled','overrun'}),Decimal(0))),
            'reserved_usd':float(sum((money(e['reserved_usd']) for e in byid.values() if e['status']=='reserved'),Decimal(0))),
            'unknown_charge':any(e['status'] in {'unknown','overrun'} for e in byid.values()),'operations':byid}


def reserve(root,s,p,c,plan):
    a=p['authorization'];require(a['live_collection'],'No applicable live-collection authorization')
    check_active(p);require(stamp(a['period_start'])<=datetime.now(timezone.utc)<=stamp(a['period_end']),'Outside authorized spending period')
    amount=money(plan['worst_case_usd']);require(amount<=money(a['per_cycle_usd']),'Cycle budget exhausted')
    check=plan['price_balance_check'];stamp(check['checked_at']);require(0<=(datetime.now(timezone.utc)-stamp(check['checked_at'])).total_seconds()<=3600,'Price/balance check must be current within one hour')
    evidence=safe(root,check['evidence_ref']);require(evidence.is_file() and digest(evidence.read_bytes())==check['sha256'],'Missing price/balance evidence')
    require(check['providers']==p['collection_settings'],'Provider/settings substitution prohibited')
    require(amount<=money(check['available_credits_usd']),'Insufficient existing credits; never top up')
    summary=budget_summary(root,s);require(not summary['unknown_charge'],'Unknown prior charge needs reconciliation')
    op=c['cycle_id']+'-collection'
    if op in summary['operations']:return
    require(amount+money(summary['reserved_usd'])<=money(check['available_credits_usd']),'Existing credits insufficient including in-flight reservations')
    period=[e for e in summary['operations'].values() if stamp(a['period_start'])<=stamp(e['at'])<=stamp(a['period_end'])]
    used=sum((money(e['actual_usd'] if e['status']=='settled' else e['reserved_usd']) for e in period),Decimal(0))
    require(used+amount<=money(a['period_limit_usd']),'Period budget exhausted including in-flight reservations')
    append(root,s,'budget-log.jsonl',{'operation_id':op,'cycle_id':c['cycle_id'],'status':'reserved','reserved_usd':float(amount),'actual_usd':None,'synthetic':s['synthetic'],'evidence_ref':check['evidence_ref'],'evidence_sha256':check['sha256']})


def settle(root,s,p,c,actual):
    op=c['cycle_id']+'-collection';summary=budget_summary(root,s);old=summary['operations'].get(op)
    require(old,'No outstanding reservation; no implicit paid retry')
    if old['status']=='settled':
        require(actual is not None and money(actual)==money(old['actual_usd']),'Changed reconciled actual cost');return
    require(old['status']=='reserved','Unknown/overrun charge requires attributed reconciliation')
    status='unknown' if actual is None else ('overrun' if money(actual)>money(old['reserved_usd']) else 'settled')
    if actual is not None:actual=float(money(actual))
    append(root,s,'budget-log.jsonl',{'operation_id':op,'cycle_id':c['cycle_id'],'status':status,'reserved_usd':old['reserved_usd'],'actual_usd':actual,'synthetic':s['synthetic']})
    require(actual is not None,'Unknown charge recorded; reconcile before continuing')
    require(money(actual)<=money(old['reserved_usd']),'Actual charge exceeded reservation; stop and reconcile')


def reconcile_cost(root,path):
    """Register actual billing evidence; never repeat a provider operation."""
    with run_lock(root):
        s,p=load(root);item=read_json(path);identifier(item['instruction_id'])
        require(item['reviewer'] and item['authority'] and item['notes'],'Attributed billing reconciliation required')
        require(item['synthetic']==s['synthetic'],'Synthetic billing cannot reconcile a real charge')
        stamp(item['at']);require(stamp(item['at'])<=datetime.now(timezone.utc),'Future reconciliation')
        op=item['operation_id'];entry=budget_summary(root,s)['operations'].get(op)
        require(entry and entry['status'] in {'unknown','overrun'},'Only unresolved charges may be reconciled')
        actual=money(item['actual_usd']);source=Path(item['evidence_file'])
        require(source.is_file() and not source.is_symlink(),'Actual billing evidence required')
        data=source.read_bytes();require(item['excerpt'] and item['excerpt'] in data.decode(),'Billing excerpt not present')
        rel='decisions/'+item['instruction_id']+'-billing.txt';write_new(root/rel,data,readonly=True)
        saved={k:v for k,v in item.items() if k!='evidence_file'}
        saved.update(evidence_ref=rel,evidence_sha256=digest(data))
        record='decisions/'+item['instruction_id']+'-billing.json';write_new(root/record,json_bytes(saved),readonly=True)
        append(root,s,'budget-log.jsonl',{'operation_id':op,'cycle_id':entry['cycle_id'],'status':'settled','actual_usd':float(actual),
            'reserved_usd':entry['reserved_usd'],'synthetic':s['synthetic'],'reconciliation_ref':record,'reconciliation_sha256':digest(json_bytes(saved)),
            'evidence_ref':rel,'evidence_sha256':digest(data),'note':'Actual cost reconciliation; no new collection authorized. Future cycles still require active policy and remaining allowance.'})
    return {'status':'reconciled','operation_id':op,'actual_usd':float(actual),'new_paid_calls_by_helper':0}


def checkpoint(root,s,c):
    c['updated_at']=now();rel=f'cycles/{c["cycle_id"]}/manifest.json';path=root/rel
    replace_file(path,json_bytes(c)) if path.exists() else write_new(path,json_bytes(c))
    s['cycles'][c['cycle_id']]={'sha256':digest(path.read_bytes())};s['current_cycle']=c['cycle_id'];save(root,s)


def artifact(root,c,name,data):
    rel=f'cycles/{c["cycle_id"]}/{name}';path=root/rel
    require(not path.exists(),'Stage artifact exists without checkpoint; inspect interrupted write')
    write_new(path,json_bytes(data) if not isinstance(data,bytes) else data,readonly=True)
    c['artifacts'][rel]=digest(path.read_bytes());return rel


def working(root,s,ref):
    require(ref in s['sources'] and s['sources'][ref]['kind']=='w2','Unregistered W2 reference')
    return s['sources'][ref]['working_ref']


def action_key(company,a,intent):
    target=w2.upstream.canonical_page(a['target_locator']) if a['target_locator'].startswith(('https://','http://')) else ' '.join(a['target_locator'].casefold().split())
    return 'K'+digest(json_bytes([company,a['lane'],target,intent.casefold().strip()]))[:20]


def reconcile(root,s,c,ref,mappings):
    work=working(root,s,ref);m,_,_,_,decisions,rows,_,_=w2.load(root/work,current=True)
    existing=latest_actions(root,s);selected=[];changes=[]
    for a in rows:
        mapping=mappings.get(a['action_id'],{});intent=mapping.get('intent',a['title'])
        key=action_key(s['company_id'],a,intent)
        if mapping.get('same_as'):
            require(mapping.get('rationale') and mapping['same_as'] in existing,'Semantic mapping needs existing key and rationale')
            key=mapping['same_as'];require(existing[key]['lane']==a['lane'],'Semantic mapping cannot cross lanes')
        state=m['actions'][a['action_id']];version={'revision':state['revision'],'fingerprint':state['fingerprint'],'evidence_digest':digest(json_bytes(m['source_input_hashes']))}
        old=existing.get(key)
        record={'action_key':key,'intent':intent,'lane':a['lane'],'title':a['title'],'target':a['target_locator'],'owner_role':a['owner_role'],
                'source_ref':ref,'working_ref':work,'source_run_id':m['run_id'],'source_action_id':a['action_id'],**version,
                'artifact_ref':work+'/'+a['artifact_ref'] if a['artifact_ref'] else None,'asset_hashes':state['asset_hashes'],
                'preparation_status':a['preparation_status'],'claim_mode':a['claim_mode'],'evidence_status':a['evidence_status'],
                'decision_state':state['decision_state'],'execution_state':'not-executed','verification_state':'unknown',
                'dependencies':refs(a['dependencies']),'verification_plan':a['verification_plan'],'decision_request':a['decision_request'],
                'decision_refs':[work+'/decisions.jsonl#'+d['decision_id'] for d in decisions if d['action_id']==a['action_id'] and d['fingerprint']==state['fingerprint'] and d['revision']==state['revision']],
                'requires_new_decision':False,'last_cycle':c['cycle_id'],'semantic_mapping':mapping}
        selected.append(key)
        if old and all(old[k]==version[k] for k in version) and not mapping.get('reopen'):
            changes.append({'key':key,'event':'unchanged-reused'});continue
        if old and old.get('candidate') and all(old['candidate'][k]==version[k] for k in version) and not mapping.get('reopen'):
            changes.append({'key':key,'event':'suppressed-reused'});continue
        if old and old['decision_state'] in {'rejected','deferred'} and not mapping.get('reopen'):
            record={**old,'candidate':record,'suppression_reason':'Rejected/deferred work stays suppressed until explicit reopen; new evidence can be reviewed without silently resetting the prior decision.'}
            event='suppressed-candidate'
        else:
            if old:
                reopen=mapping.get('reopen')
                if old['decision_state'] in {'rejected','deferred'}:
                    require(reopen and all(reopen.get(k) for k in ('reviewer','authority','reason','at')),'Reopen needs actual attributed instruction');stamp(reopen['at'])
                record.update(decision_state='blocked' if a['preparation_status']=='blocked' else 'awaiting-decision',requires_new_decision=True)
                event='changed-review-required'
            else:event='new'
        append(root,s,'action-ledger.jsonl',{'action_key':key,'cycle_id':c['cycle_id'],'event':event,'record':record})
        existing[key]=record;changes.append({'key':key,'event':event})
    return {'selected_keys':selected,'changes':changes,'new_action_count':sum(x['event']=='new' for x in changes)}


def binding(a):return {k:a[k] for k in ('action_key','revision','fingerprint','evidence_digest')}


def instruction_recorded(root,s,item):
    iid=item['instruction_id'];identifier(iid)
    seen=[e for e in log_rows(root,s,'control-events.jsonl') if e['instruction_id']==iid]
    if seen:
        require(seen[-1]['input_sha256']==digest(json_bytes(item)),'Instruction ID reused with changed contents')
        return True
    return False


def control_record(root,s,c,item):
    if instruction_recorded(root,s,item):return False
    iid=item['instruction_id'];raw_hash=digest(json_bytes(item))
    require(item['reviewer'] and item['authority'] and item['notes'],'Attributed actual instruction required')
    require(item['synthetic']==s['synthetic'],'Synthetic instructions cannot be used on real company')
    stamp(item['at']);require(stamp(item['at'])<=datetime.now(timezone.utc),'Instruction timestamp is in the future')
    actions=latest_actions(root,s);a=actions.get(item['action_key']);require(a,'Unknown action key')
    require(item['binding']==binding(a),'Stale action/revision/evidence binding')
    kind=item['kind'];saved=dict(item)
    if kind=='decision':
        w2.decide(Args(run=root/a['working_ref'],action=a['source_action_id'],revision=a['revision'],fingerprint=a['fingerprint'],
            decision=item['decision'],reviewer=item['reviewer'],role='synthetic-reviewer' if s['synthetic'] else item['reviewer_role'],authority=item['authority'],notes=item['notes']))
        s['working'][a['working_ref']]['hashes']=w2.files(root/a['working_ref']);save(root,s)
        wm=read_json(root/a['working_ref']/'execution-manifest.json')
        log=(root/a['working_ref']/'decisions.jsonl').read_text().splitlines();decision=json.loads(log[-1])
        a={**a,'decision_state':wm['actions'][a['source_action_id']]['decision_state'],'requires_new_decision':False,
           'decision_refs':[*a['decision_refs'],a['working_ref']+'/decisions.jsonl#'+decision['decision_id']]}
        append(root,s,'action-ledger.jsonl',{'action_key':a['action_key'],'cycle_id':c['cycle_id'],'event':'actual-decision','record':a})
    elif kind=='operation-authorization':
        require(item['operation']=='copy-reviewed-asset' and s['synthetic'],'Only synthetic local copy execution is implemented')
        require(item['scope']=='synthetic-local-copy-only' and item['target'].startswith('sandbox/'),'Confined operation scope required')
        safe(root,item['target']);identifier(item['operation_id']);stamp(item['valid_until'])
        require(item['operation_id'] not in authorization_records(root,s),'Operation ID already authorized; cannot overwrite')
        require(money(item['cost_limit_usd'])==0,'Local reference operation costs zero')
    elif kind=='revoke-authorization':
        identifier(item['operation_id']);auth=authorization_records(root,s).get(item['operation_id'])
        require(auth and auth['binding']==item['binding'],'Unknown or differently bound operation authorization')
    elif kind in {'manual-receipt','manual-verification'}:
        require(item['target']==a['target'],'Manual evidence target mismatch')
        source=Path(item['evidence_file']);require(source.is_file() and not source.is_symlink(),'Actual evidence file required')
        data=source.read_bytes();require(item['excerpt'] and item['excerpt'] in data.decode(),'Exact manual evidence excerpt missing')
        rel='decisions/'+iid+'-evidence.txt';write_new(root/rel,data,readonly=True)
        saved.pop('evidence_file');saved.update(evidence_ref=rel,evidence_sha256=digest(data))
        status='executed-unverified' if kind=='manual-receipt' else 'operator-verified'
        if kind=='manual-verification':
            receipts=log_rows(root,s,'execution-receipts.jsonl')
            require(any(e.get('receipt_id')==item['execution_receipt_id'] and e.get('binding')==binding(a) and e['status']=='executed-unverified' for e in receipts),'Verification requires a matching actual execution receipt')
            require(item['acceptance_checks'] and item['verification_method'] in {'direct-operator-inspection','supplied-evidence'},'Actual verification method/checks required')
        receipt={**saved,'receipt_id':iid,'cycle_id':c['cycle_id'],'status':status,'provenance':'founder/operator-reported; not independently inspected by the helper','actual_cost_usd':item.get('actual_cost_usd')}
        if receipt['actual_cost_usd'] is not None:money(receipt['actual_cost_usd'])
        append(root,s,'execution-receipts.jsonl',receipt)
        a={**a,'execution_state':'executed-unverified' if kind=='manual-receipt' else 'executed','verification_state':'unknown' if kind=='manual-receipt' else 'operator-verified','execution_receipt_ref':iid}
        append(root,s,'action-ledger.jsonl',{'action_key':a['action_key'],'cycle_id':c['cycle_id'],'event':kind,'record':a})
    else:raise ValueError('Unknown control instruction kind')
    rel='decisions/'+iid+'.json';write_new(root/rel,json_bytes(saved),readonly=True)
    append(root,s,'control-events.jsonl',{'instruction_id':iid,'input_sha256':raw_hash,'kind':kind,'ref':rel,'sha256':digest(json_bytes(saved)),'cycle_id':c['cycle_id']})
    return True


def authorization_records(root,s):
    records={}
    for e in log_rows(root,s,'control-events.jsonl'):
        w2.check_hashes(root,{e['ref']:e['sha256']});d=read_json(root/e['ref'])
        if d['kind']=='operation-authorization':
            require(d['operation_id'] not in records,'Operation ID already used; issue a new explicit authorization')
            records[d['operation_id']]=d
        if d['kind']=='revoke-authorization' and d['operation_id'] in records:records[d['operation_id']]={**records[d['operation_id']],'revoked':True}
    return records


def execute_local(root,s,p,c):
    results=[]
    if not p['synthetic_local_execution_enabled']:return results
    require(s['synthetic'],'No real local execution authorization in this milestone')
    for op,auth in authorization_records(root,s).items():
        if auth.get('revoked') or stamp(auth['valid_until'])<datetime.now(timezone.utc):continue
        a=latest_actions(root,s).get(auth['action_key'])
        if not a or binding(a)!=auth['binding'] or a['decision_state']!='approved' or a['requires_new_decision']:continue
        wm=w2.load(root/a['working_ref'],current=True)[0]
        require(wm['actions'][a['source_action_id']]['decision_state']=='approved','W2 approval revoked/changed')
        if a['preparation_status']!='ready_for_review' or a['claim_mode']!='verified-copy' or a['evidence_status']!='supported':
            results.append({'operation_id':op,'status':'blocked','reason':'Only supported verified-copy assets may enter the synthetic executor'});continue
        all_actions=latest_actions(root,s)
        deps=[x for x in all_actions.values() if x['working_ref']==a['working_ref'] and x['source_action_id'] in a['dependencies']]
        if len(deps)!=len(a['dependencies']) or any(x['verification_state'] not in {'verified-local','operator-verified'} for x in deps):
            results.append({'operation_id':op,'status':'blocked','reason':'Prerequisites are not verified complete'});continue
        receipts=[x for x in log_rows(root,s,'execution-receipts.jsonl') if x.get('operation_id')==op or x.get('binding')==binding(a)]
        if receipts:
            results.append({'operation_id':op,'status':'already-recorded','last_status':receipts[-1]['status']});continue
        target=safe(root,auth['target']);require(not target.exists(),'Refuse overwrite or ambiguous prior side effect; reconcile before any repeat')
        source=safe(root,a['artifact_ref']);data=source.read_bytes();expected=digest(data)
        require(expected in a['asset_hashes'].values(),'Approved asset bytes changed')
        base={'operation_id':op,'cycle_id':c['cycle_id'],'binding':binding(a),'target':auth['target'],'asset_ref':a['artifact_ref'],'expected_sha256':expected,
              'executor':'stdlib-confined-synthetic-copy','authorization_ref':'decisions/'+auth['instruction_id']+'.json','actual_cost_usd':0,'synthetic':True}
        append(root,s,'execution-receipts.jsonl',{**base,'receipt_id':op+'-attempt','status':'attempted'})
        try:
            write_new(target,data)
            append(root,s,'execution-receipts.jsonl',{**base,'receipt_id':op+'-execution','status':'executed-unverified'})
            require(target.read_bytes()==data,'Local verification failed')
            proof='decisions/'+op+'-verification.json';payload={'target':auth['target'],'actual_sha256':digest(target.read_bytes()),'expected_sha256':expected,'method':'Read back exact resulting bytes','checked_at':now(),'synthetic':True}
            write_new(root/proof,json_bytes(payload),readonly=True)
            append(root,s,'execution-receipts.jsonl',{**base,'receipt_id':op+'-verification','status':'verified-local','evidence_ref':proof,'evidence_sha256':digest(json_bytes(payload))})
            a={**a,'execution_state':'executed','verification_state':'verified-local','execution_receipt_ref':op+'-verification'}
            append(root,s,'action-ledger.jsonl',{'action_key':a['action_key'],'cycle_id':c['cycle_id'],'event':'actual-synthetic-local-verification','record':a})
            results.append({'operation_id':op,'status':'verified-local'})
        except Exception as exc:
            append(root,s,'execution-receipts.jsonl',{**base,'receipt_id':op+'-failure','status':'failed-or-ambiguous','error':str(exc)})
            raise
    return results


def render(root,s,p,c):
    actions=latest_actions(root,s);budget=budget_summary(root,s)
    cycle_reserved=sum(money(e['reserved_usd']) for e in budget['operations'].values() if e['cycle_id']==c['cycle_id'] and e['status']=='reserved')
    remaining=max(Decimal(0),money(p['authorization']['per_cycle_usd'])-money(c.get('actual_treg_cost_usd',0))-cycle_reserved)
    auth=p['authorization']
    period=[e for e in budget['operations'].values() if auth['period_start'] and auth['period_end'] and stamp(auth['period_start'])<=stamp(e['at'])<=stamp(auth['period_end'])]
    period_used=sum((money(e['actual_usd'] if e['status'] in {'settled','overrun'} else e['reserved_usd']) for e in period),Decimal(0))
    period_remaining=max(Decimal(0),money(auth['period_limit_usd'])-period_used)
    comparisons=read_json(root/c['comparison_ref']) if c.get('comparison_ref') else {'summary':[]}
    pending=[a for a in actions.values() if a['decision_state'] in {'awaiting-decision','revise','blocked'}]
    approved=[a for a in actions.values() if a['decision_state']=='approved' and a['execution_state']=='not-executed']
    done=[a for a in actions.values() if a['execution_state']!='not-executed']
    lines=[f"# {s['company_id']} — recurring discoverability brief",'',f"Cycle {c['cycle_id']} · {c['data_mode']} · {p['mode']}",'',
      'Historical replay: no fresh answers or research were collected.' if c['data_mode']=='historical-replay' else ('Entirely synthetic fixture cycle; no real company observations or approvals.' if s['synthetic'] else 'Actual collection status and dates are preserved in the linked source run.'),
      f"Data dates: {', '.join(c.get('data_dates',[])) or 'not available'}. Status: {c['status']}.",'', '## What changed', '']
    for row in comparisons['summary']:
        n=row['paired_distinct_successful_assessed']
        lines.append(f"{row['engine']} / {row['class']}: target mentions {row['prior_target_mentions']}/{n} → {row['current_target_mentions']}/{n} paired assessed draws; {row['not_comparable']} not comparable; {row['same_observation_replays']} repeated originals.")
    for row in [r for r in comparisons.get('pairs',[]) if r.get('new_recommended_vendors') or r.get('removed_recommended_vendors')][:2]:
        lines.append(f"{row['current_prompt']} / {row['engine']}: newly recommended {', '.join(row['new_recommended_vendors']) or 'none'}; no longer recommended {', '.join(row['removed_recommended_vendors']) or 'none'} in this paired sample.")
    if any(any(x.get('classification_gaps',{}).values()) for x in comparisons.get('pairs',[])):lines.append('Vendor classification coverage differs: unassessed alternatives are not lost recommendations. Inspect saved answers before claiming a shortlist change.')
    if not comparisons['summary']:lines.append('No comparable history available; no change or trend claimed.')
    delta=c.get('reconciliation',{})
    lines += [f"{delta.get('new_action_count',0)} new ledger entries; unchanged work is reused, and deferred/rejected work stays suppressed. See [comparison](./{c.get('comparison_ref','')}) and [history](./action-ledger.jsonl) for exact evidence.",'','## Decisions and execution','']
    for a in pending[:3]:
        lines += [f"{a['title']} — {a['decision_state']}. {a['decision_request']} Revision {a['revision']}; key {a['action_key']}. Asset: [{a['source_action_id']}](./{a['artifact_ref']}) ."]
    if not pending:lines.append('No new founder decisions required. No filler recommendations prepared.')
    lines += [f"Approved awaiting execution: {len(approved)}. Actual execution receipts: {len(done)} action(s); verification states: {', '.join(sorted({a['verification_state'] for a in done})) or 'none'}. Approval is not implementation or a verified outcome.",'','## Next and limits','',
        'Blockers: '+('; '.join(c.get('errors',[])) or 'Conditional claims, unverified sources and execution permissions remain explicit in the linked assets.'),
        f"Treg cycle spend: ${c.get('actual_treg_cost_usd',0):.4f}; workspace actual ${budget['actual_usd']:.4f}, reserved ${budget['reserved_usd']:.4f}; authorized cycle ceiling ${float(money(p['authorization']['per_cycle_usd'])):.4f}. Remaining cycle/period allowances ${remaining:.4f}/${period_remaining:.4f}. Unknown charge: {budget['unknown_charge']}. Model/subscription cost is unmetered here and excluded.",
        f"Next trigger: {p['cadence']['schedule'] or 'owner-configured cadence pending'} ({p['cadence']['timezone']}); schedule {'enabled in policy only' if p['cadence']['enabled'] else 'disabled'}. No persistent scheduler deployment is claimed.",
        'Delivery: saved privately to this workspace; no message was sent. Single draws and unknown model/session/location limit inference; no causal, demand or visibility trend claim. Full evidence, pending choices and history remain available.','']
    md='\n'.join(lines);require(len(md.split())<=550,'Recurring brief exceeds 550 words; shorten decision fields or use detailed ledger')
    html_text=presentation.render_markdown(md, kind='automation', actions=list(actions.values()),
        company=presentation.company_name((root/c['w1_ref']/'context/company-profile.md').read_text(), s['company_id']))
    rev=c.get('brief_revision',0)+1
    for suffix,content in [('md',md.encode()),('html',html_text.encode())]:
        archived=re.sub(rb'\]\(\./',b'](../../',content) if suffix=='md' else content
        artifact(root,c,f'brief-{rev:03d}.{suffix}',archived)
        path=root/('recurring-brief.'+suffix);replace_file(path,content) if path.exists() else write_new(path,content)
        s['outputs'][path.name]=digest(content)
    c['brief_revision']=rev;c['delivery']={'method':'private-file','status':'saved','message_sent':False,'at':now()};save(root,s)


def result(c,cached=False):
    return {'cycle_id':c['cycle_id'],'status':c['status'],'stage':c.get('stage'),'pending_decision_count':c.get('pending_decision_count',0),'gates':c.get('errors',[]),'jobs':c.get('jobs',[]),'cached':cached,'new_paid_calls_by_helper':0,'scheduler_deployed':False}


def run(args):
    root=private_destination(args.workspace)
    with run_lock(root):
        s,p=load(root);job=read_json(args.job);identifier(job['trigger_id'])
        require(job['data_mode'] in {'historical-replay','synthetic','live'},'Invalid data mode')
        require((job['data_mode']=='synthetic')==s['synthetic'] or (job['data_mode']=='historical-replay' and not s['synthetic']),'Synthetic/replay identity conflict')
        cid='cycle-'+digest(job['trigger_id'].encode())[:20];path=root/f'cycles/{cid}/manifest.json'
        instructions=read_json(args.instructions) if args.instructions else []
        completion=read_json(args.completion) if args.completion else {}
        if path.exists():
            c=read_json(path);require(c['job_sha256']==digest(json_bytes(job)),'Same trigger ID cannot change request; use a new trigger')
            if c['status']=='complete':
                # Completion packets only feed unfinished stages. A repeated control
                # packet must return before execution, delivery or any state write,
                # even with --resume and even after a newer cycle has completed.
                recorded=[instruction_recorded(root,s,item) for item in instructions]
                if all(recorded):return result(c,True)
            if c['status'] in {'failed','blocked'} and not args.resume:return result(c,True)
            require(s['current_cycle']==cid,
                'Cycle has been superseded; use the current cycle for new instructions after checking the current action binding. '
                'For revised assets, use a new trigger with current source refs. Inspect unfinished historical work before continuing; do not replay it.')
        else:
            c={'schema_version':VERSION,'cycle_id':cid,'trigger_id':job['trigger_id'],'trigger_type':job['trigger_type'],'data_mode':job['data_mode'],
               'job_sha256':digest(json_bytes(job)),'started_at':now(),'updated_at':now(),'status':'ready','stage':None,'checkpoints':{},'artifacts':{},'errors':[],'jobs':[],
               'w1_ref':job.get('w1_ref',s['baseline']['w1']),'w2_ref':job.get('w2_ref',s['baseline']['w2']),'prior_w1_ref':job.get('prior_w1_ref',s['baseline']['prior_w1']),
               'actual_treg_cost_usd':0,'model_cost_usd':None,'model_cost_provenance':'unmetered runtime/subscription; not included in Treg spend'}
            artifact(root,c,'job.json',job);checkpoint(root,s,c)
        try:
            check_active(p)
            if job['trigger_type']=='scheduled':require(p['cadence']['enabled'],'Schedule disabled; no recurring activation implied')
            require(job['trigger_type'] in {'ad-hoc','scheduled','after-change','timer-smoke'},'Unknown trigger type')
            if job['trigger_type']=='timer-smoke':require(s['synthetic'],'Timer smoke is synthetic only')
            c['errors']=[];c['jobs']=[];c['policy_version']=p['version'];c['policy_sha256']=s['policy_sha256']
            c['capabilities']=job.get('capabilities',{'private_files':'validated locally','qualitative_agent':'not attested by helper','provider':'unused in replay','web':'unused in replay','delivery':'private-file'})
            for stage in STAGES:
                if stage in c['checkpoints']:continue
                c['stage']=stage;c['status']='running';checkpoint(root,s,c);started=now()
                if stage=='preflight':
                    require(c['w1_ref'] in s['sources'] and s['sources'][c['w1_ref']]['kind']=='w1','Unregistered current W1')
                    m,_,prompts,obs,_,_=comparison.read(root/c['w1_ref'])
                    require(digest((root/c['w1_ref']/'context/company-profile.md').read_bytes())==p['context']['profile_sha256'],'Context changed; new baseline required')
                    actual=[{'prompt_id':x['prompt_id'],'text_sha256':digest(x['exact_prompt'].encode()),'prompt_class':x['prompt_class']} for x in prompts]
                    require(actual==p['core_prompts'],'Core prompt scope changed; new reviewed baseline required')
                    require(m['canonical_domain']==p['context']['canonical_domain'],'Canonical company mismatch')
                    require(all({k:o.get(k) for k in comparison.REQUEST_FIELDS} in p['collection_settings'] for o in obs),'Collection settings differ from policy')
                elif stage=='observe':
                    if job['data_mode']=='live' or job.get('simulate_collection'):
                        require(job['data_mode']=='live' or s['synthetic'],'Only synthetic runs may simulate collection')
                        require(p['authorization']['live_collection'],'No applicable live-collection authorization')
                        plan=c.get('collection_plan') or completion.get('collection') or job.get('collection')
                        if not plan:
                            c.update(status='awaiting-agent',jobs=[{'stage':'observe','required':'Check current permitted provider pricing and existing balance; save evidence and supply collection worst-case plan before any paid request.'}]);checkpoint(root,s,c);return result(c)
                        existing_charge=budget_summary(root,s)['operations'].get(cid+'-collection')
                        # Receiving an already captured result is not a new paid request or quote.
                        if not (completion.get('w1_source') and existing_charge):reserve(root,s,p,c,plan)
                        if not c.get('collection_plan'):
                            c['collection_plan']=plan;artifact(root,c,'collection-plan.json',plan);checkpoint(root,s,c)
                        if not completion.get('w1_source'):
                            c.update(status='awaiting-agent',jobs=[{'stage':'observe','skill':'skills/buyer-discovery-intelligence/SKILL.md','required':'Complete actual W1 run plus actual cost reconciliation; no retries or provider substitution','budget_reserved':plan['worst_case_usd']}]);checkpoint(root,s,c);return result(c)
                        ref=import_package(root,s,completion['w1_source'],'w1');new=comparison.read(root/ref)
                        require(digest((root/ref/'context/company-profile.md').read_bytes())==p['context']['profile_sha256'],'Collected context differs from accepted scope')
                        require([{'prompt_id':x['prompt_id'],'text_sha256':digest(x['exact_prompt'].encode()),'prompt_class':x['prompt_class']} for x in new[2]]==p['core_prompts'],'Collected prompts differ')
                        require(all({k:o.get(k) for k in comparison.REQUEST_FIELDS} in p['collection_settings'] for o in new[3]),'Collected settings differ from policy')
                        if not s['synthetic']:require(all(stamp(o['captured_at'])>=stamp(c['started_at']) for o in new[3]),'Old captures cannot be labelled fresh collection')
                        settle(root,s,p,c,completion.get('actual_treg_cost_usd'));c['actual_treg_cost_usd']=completion['actual_treg_cost_usd'];c['w1_ref']=ref
                    else:
                        op=cid+'-replay'
                        if op not in budget_summary(root,s)['operations']:append(root,s,'budget-log.jsonl',{'operation_id':op,'cycle_id':cid,'status':'settled','reserved_usd':0,'actual_usd':0,'synthetic':s['synthetic'],'reason':'Historical/imported costs excluded; no fresh collection'})
                    data=comparison.read(root/c['w1_ref']);c['data_dates']=sorted({(o['captured_at'] or 'unknown')[:10] for o in data[3]})
                    c['observations']={'count':len(data[3]),'success':sum(o['status']=='success' for o in data[3]),'new_collection':job['data_mode']=='live'}
                elif stage=='compare':
                    previous=safe(root,c['prior_w1_ref']) if c['prior_w1_ref'] else None
                    if previous:require(c['prior_w1_ref'] in s['sources'],'Unregistered comparator')
                    data=comparison.compare(previous,root/c['w1_ref'],scope_equivalence=job.get('scope_equivalence',''))
                    c['comparison_ref']=artifact(root,c,'comparisons.json',data)
                elif stage=='act':
                    if completion.get('w2_source'):c['w2_ref']=import_package(root,s,completion['w2_source'],'w2')
                    if job.get('action_mode')=='no-new-action' or completion.get('no_new_action_reason'):
                        c['no_new_action_reason']=completion.get('no_new_action_reason') or job.get('no_new_action_reason');require(c['no_new_action_reason'],'No-new-action cycle needs an evidence-based rationale');c['w2_ref']=None
                    elif c['w2_ref']:
                        wm=validate_package(root/c['w2_ref'],'w2')
                        current=s['sources'][c['w1_ref']]
                        if wm['source_workflow_1_run_id']!=current['run_id'] or wm['source_input_hashes']!=current['hashes']:c['w2_ref']=None
                    if not c['w2_ref'] and not c.get('no_new_action_reason'):
                        c.update(status='awaiting-agent',jobs=[{'stage':'act','skill':'skills/discovery-execution/SKILL.md','input_ref':c['w1_ref'],'required':'Prepare only material new/revision/verification work after consulting persistent action ledger; submit validated W2 or justified no-new-action result'}]);checkpoint(root,s,c);return result(c)
                elif stage=='reconcile':
                    c['reconciliation']=reconcile(root,s,c,c['w2_ref'],job.get('action_mappings',{})) if c['w2_ref'] else {'selected_keys':[],'changes':[],'new_action_count':0,'reason':c['no_new_action_reason']}
                elif stage=='deliver':pass
                c['checkpoints'][stage]={'started_at':started,'finished_at':now()};checkpoint(root,s,c)
                if args.stop_after==stage:
                    require(s['synthetic'],'Failure injection is synthetic only');raise RuntimeError('Explicit synthetic interruption after '+stage)
            for item in instructions:control_record(root,s,c,item)
            c['execution_checks']=execute_local(root,s,p,c)
            c['status']='complete';c['stage']='review-checkpoint';c['finished_at']=now();c['jobs']=[]
            c['pending_decision_count']=sum(a['decision_state'] in {'awaiting-decision','revise','blocked'} for a in latest_actions(root,s).values())
            render(root,s,p,c);s['last_successful_cycle']=cid;checkpoint(root,s,c)
            return result(c)
        except (ValueError,OSError,KeyError,TypeError,RuntimeError) as exc:
            c.update(status='failed' if isinstance(exc,RuntimeError) else 'blocked',errors=[str(exc)],jobs=[])
            checkpoint(root,s,c)
            return result(c)


def validate(root):
    s,p=load(root)
    authorization_records(root,s)
    for e in log_rows(root,s,'control-events.jsonl'):
        w2.check_hashes(root,{e['ref']:e['sha256']});d=read_json(root/e['ref'])
        if d.get('evidence_ref'):w2.check_hashes(root,{d['evidence_ref']:d['evidence_sha256']})
    for e in log_rows(root,s,'budget-log.jsonl'):
        if e.get('evidence_sha256'):w2.check_hashes(root,{e['evidence_ref']:e['evidence_sha256']})
        if e.get('reconciliation_ref'):w2.check_hashes(root,{e['reconciliation_ref']:e['reconciliation_sha256']})
    for e in log_rows(root,s,'execution-receipts.jsonl'):
        require(e.get('synthetic',False)==s['synthetic'],'Receipt synthetic identity mismatch')
        if e.get('evidence_ref'):w2.check_hashes(root,{e['evidence_ref']:e['evidence_sha256']})
        if e['status']=='verified-local':require(digest(safe(root,e['target']).read_bytes())==e['expected_sha256'],'Verified local target drifted; reconcile')
    return {'validation':'PASS','cycles':len(s['cycles']),'actions':len(latest_actions(root,s)),'budget':{k:v for k,v in budget_summary(root,s).items() if k!='operations'},'scheduler_deployed':False,'note':'Integrity and deterministic lifecycle checks, not factual truth, authorization authenticity or external platform certification.'}


def parser():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    i=sub.add_parser('init');i.add_argument('--workspace',type=Path,required=True);i.add_argument('--policy',type=Path,required=True);i.add_argument('--w1',type=Path,required=True);i.add_argument('--w2',type=Path,required=True);i.add_argument('--prior-w1',type=Path)
    r=sub.add_parser('run');r.add_argument('--workspace',type=Path,required=True);r.add_argument('--job',type=Path,required=True);r.add_argument('--instructions',type=Path);r.add_argument('--completion',type=Path);r.add_argument('--resume',action='store_true');r.add_argument('--stop-after',choices=STAGES,help=argparse.SUPPRESS)
    v=sub.add_parser('validate');v.add_argument('--workspace',type=Path,required=True)
    q=sub.add_parser('set-policy');q.add_argument('--workspace',type=Path,required=True);q.add_argument('--policy',type=Path,required=True)
    b=sub.add_parser('reconcile-cost');b.add_argument('--workspace',type=Path,required=True);b.add_argument('--record',type=Path,required=True)
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.command=='init':out=init(args)
        elif args.command=='run':out=run(args)
        elif args.command=='reconcile-cost':out=reconcile_cost(private_destination(args.workspace),args.record)
        elif args.command=='set-policy':out=set_policy(private_destination(args.workspace),args.policy)
        else:out=validate(args.workspace)
        print(json.dumps(out,ensure_ascii=False));return 1 if out.get('status') in {'failed','blocked'} else 0
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps({'status':'blocked','error':str(exc),'new_paid_calls_by_helper':0}),file=sys.stderr);return 1

if __name__=='__main__':raise SystemExit(main())
