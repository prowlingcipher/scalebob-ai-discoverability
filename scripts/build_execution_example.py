#!/usr/bin/env python3
"""Create an entirely synthetic Workflow 2 run outside Git; no external calls."""
import argparse
from pathlib import Path
import shutil
from types import SimpleNamespace as Args
import discovery_execution as w

ROOT = Path(__file__).resolve().parents[1]

def build(run, mode='comprehensive', decisions=True):
    fixture = ROOT / 'examples/execution/input'
    w.init(Args(source=ROOT/'examples/discovery/worked', run=run,
        run_id='synthetic-execution-001', scope='Fictional task ownership and CSV evaluation',
        mode=mode, max_actions=3 if mode=='workshop' else 4))
    for p in sorted((fixture/'evidence').glob('*.json')):
        snapshot=p.with_suffix('.txt')
        w.register_evidence(Args(run=run, record=p, file=snapshot if snapshot.exists() else None))
    rows=w.read_csv(fixture/'action-plan.csv',w.ACTION_COLUMNS)
    if mode=='workshop': rows=rows[:3]
    for a in rows:
        shutil.copyfile(fixture/a['artifact_ref'],run/a['artifact_ref'])
    (run/'action-plan.csv').write_bytes(w.csv_bytes(w.ACTION_COLUMNS,rows))
    w.prepare(run)
    if decisions:
        def decision(aid, value):
            state=w.read_json(run/'execution-manifest.json')['actions'][aid]
            w.decide(Args(run=run,action=aid,revision=state['revision'],fingerprint=state['fingerprint'],
                decision=value,reviewer='Fictional reviewer',role='synthetic-reviewer',
                authority='Synthetic demonstration only',notes='No actual founder or external authorization.'))
        decision('A001','approve')
        with (run/'assets/A001-page-change.md').open('a') as f:
            f.write('\nRevision demonstration: require a fresh sample before using this copy.\n')
        w.prepare(run)  # approval of revision 1 does not apply to revision 2
        decision('A002','revise')
        decision('A003','defer')
        if mode=='comprehensive': decision('A004','reject')
    w.load(run,current=True)
    return run

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',required=True,type=Path)
    p.add_argument('--mode',choices=['workshop','comprehensive'],default='comprehensive')
    a=p.parse_args()
    print(build(a.run,a.mode))
