#!/usr/bin/env python3
"""One bounded invocation of the same Workflow 3 agent entry; never installs a schedule."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
import time
from zoneinfo import ZoneInfo
import discovery_automation as a

ROOT=Path(__file__).resolve().parents[1]


def trigger(config,job,*,execute=False,delay=0,resume=False,instructions=None,scheduled=False):
    started=time.monotonic();a.require(0<=delay<=30,'One-shot delay must be 0–30 seconds')
    root=a.private_destination(Path(config['workspace']));s,p=a.load(root)
    a.require(config['schema_version']=='1.0' and config['accepted_by'] and config['authorization_ref'],'Actual adapter authorization required')
    a.require(config['synthetic']==s['synthetic'],'Adapter identity mismatch')
    a.check_active(p)
    if scheduled:
        a.require(p['cadence']['enabled'],'Schedule disabled')
        # Weekly reference timer: one stable identity per local calendar date; retries reuse it.
        day=datetime.now(ZoneInfo(p['cadence']['timezone'])).date().isoformat()
        job={**job,'trigger_type':'scheduled','trigger_id':'scheduled-'+day}
        existing=root/'trigger-requests'/(job['trigger_id']+'.json')
        if existing.exists():job=a.read_json(existing)
        elif s.get('last_successful_cycle'):
            last=a.read_json(root/'cycles'/s['last_successful_cycle']/'manifest.json')
            job.update(w1_ref=last['w1_ref'],prior_w1_ref=last['w1_ref'],w2_ref=last.get('w2_ref') or s['baseline']['w2'])
    a.identifier(job['trigger_id'])
    folder=root/'trigger-requests';folder.mkdir(exist_ok=True)
    jp=folder/(job['trigger_id']+'.json')
    if jp.exists():a.require(a.read_json(jp)==job,'Trigger identity already has different inputs')
    else:a.write_new(jp,a.json_bytes(job),readonly=True)
    instruction=ROOT/'skills/discovery-automation/references/agent-entry.md'
    prompt=instruction.read_text()+f'\n\nPrivate workspace: {root}\nImmutable job: {jp}\nResume requested: {resume}\nActual decision file: {instructions or "none"}\nRead policy before taking any action. Do not infer additional spending from this trigger.\n'
    kind=config['runner']['kind'];a.require(kind in {'offline-test','agent'},'Unsupported runner kind')
    if kind=='offline-test':
        a.require(s['synthetic'] and job['data_mode']=='synthetic','Offline runner is explicitly synthetic; not an AI agent')
        argv=[sys.executable,str(ROOT/'scripts/discovery_automation.py'),'run','--workspace',str(root),'--job',str(jp)]
        if resume:argv.append('--resume')
        if instructions:argv+=['--instructions',str(Path(instructions).resolve())]
        cwd=ROOT
    else:
        argv=config['runner']['argv'];cwd=Path(config['runner']['cwd'])
        a.require(isinstance(argv,list) and argv and all(isinstance(v,str) and v for v in argv),'Fixed user-configured argv required; no shell command string')
        a.require(cwd.is_dir() and config['runner']['model_cost_authorization_ref'],'Agent runtime cost/access permission required separately')
    if not execute:return {'status':'plan-only','argv':argv,'entry_prompt':prompt,'scheduler_deployed':False,'note':'No agent, timer or paid call executed.'}
    time.sleep(delay)
    lock=root/'.agent-trigger.lock'
    try:handle=lock.open('x')
    except FileExistsError:raise ValueError('Another agent trigger or interrupted runner exists; inspect before recovery') from None
    handle.close()
    try:
        # Recheck after delay/lock; never treat a duplicate as a new model job.
        s,p=a.load(root);a.check_active(p)
        if scheduled:a.require(p['cadence']['enabled'],'Schedule disabled during delay')
        cid='cycle-'+a.digest(job['trigger_id'].encode())[:20]
        cp=root/'cycles'/cid/'manifest.json'
        if cp.exists():
            old=a.read_json(cp);a.require(old['job_sha256']==a.digest(a.json_bytes(job)),'Changed trigger request')
            if old['status']=='complete' and not instructions:return {'status':'cached','cycle_id':cid,'runner_invoked':False,'scheduler_deployed':False}
            if old['status'] in {'failed','blocked'} and not resume:return {'status':'blocked','cycle_id':cid,'reason':'Explicit reviewed resume required','runner_invoked':False}
        timeout=config['runner'].get('timeout_seconds',3600);a.require(type(timeout) is int and 1<=timeout<=7200,'Invalid bounded timeout')
        try:
            proc=subprocess.run(argv,cwd=cwd,input=prompt,text=True,capture_output=True,timeout=timeout,shell=False)
            outcome={'status':'runner-returned' if proc.returncode==0 else 'runner-failed','returncode':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr}
        except subprocess.TimeoutExpired as exc:
            outcome={'status':'runner-timeout','error':'Inspect stage/billing receipts before explicit resume; no automatic retry','stdout':str(exc.stdout or ''),'stderr':str(exc.stderr or '')}
        if outcome['status']=='runner-returned':a.validate(root)
        result={**outcome,'trigger_id':job['trigger_id'],'runner_kind':kind,'runner_invoked':True,'requested_delay_seconds':delay,'elapsed_seconds':time.monotonic()-started,'at':a.now(),'scheduler_deployed':False,
            'limitation':'Offline-test is not a model agent. A returning agent process does not by itself establish live collection or deployed recurrence.'}
        receipt=root/'trigger-receipts'/f"{job['trigger_id']}-{time.time_ns()}.json";a.write_new(receipt,a.json_bytes(result),readonly=True)
        return result
    finally:lock.unlink()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--job',type=Path,required=True)
    p.add_argument('--execute',action='store_true');p.add_argument('--delay-seconds',type=float,default=0);p.add_argument('--resume',action='store_true');p.add_argument('--instructions',type=Path);p.add_argument('--scheduled',action='store_true')
    x=p.parse_args()
    try:
        out=trigger(a.read_json(x.config),a.read_json(x.job),execute=x.execute,delay=x.delay_seconds,resume=x.resume,instructions=x.instructions,scheduled=x.scheduled)
        print(json.dumps(out));return 1 if out['status'] in {'blocked','runner-failed','runner-timeout'} else 0
    except (ValueError,OSError,KeyError,TypeError) as exc:print(json.dumps({'status':'blocked','error':str(exc)}),file=sys.stderr);return 1

if __name__=='__main__':raise SystemExit(main())
