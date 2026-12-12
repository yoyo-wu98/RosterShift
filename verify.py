"""RosterShift 4.0. Read-only checks, offline by default and with --stats."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import fmean
import argparse
import hashlib
import json
from lab.credits import exhaustive

ROOT=Path(__file__).resolve().parent
LAB=ROOT/'lab'
URL='https://github.com/yoyo-wu98/RosterShift/releases/download/v4.0/RosterShift-4.0.zip'

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def hashed(name,expected):
    path=(ROOT/name).resolve()
    assert path.is_relative_to(ROOT)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,name

def summary():
    specs=list(LAB.glob('*.lock.json'))
    assert len(specs)==9
    for spec in specs:
        for name,h in read(spec)['sha256'].items():hashed(name,h)
    for spec in ROOT.glob('freeze*.json'):
        for name,h in read(spec)['hashes'].items():hashed(name,h)
    data=read(LAB/'results.json')
    assert data['cost']['total']['calls']==23301
    assert exhaustive()==read(LAB/'window.json')['exhaustive']
    for stage,n,k in [('external',80,7),('holdout-three',74,3),('holdout-five',78,5),('holdout-seven',80,7)]:
        items=read(LAB/(stage+'.json'))
        assert len({x['i'] for x in items})==len(items)==n*k
        assert Counter(Counter(x['story'] for x in items).values())=={k:n}
        for arm in items[0]['correct']:
            scores=defaultdict(int)
            for row in items:scores[row['story']]+=row['correct'][arm]
            if stage=='external':
                reference=data['external']['groups'][arm]
                key='success'
            else:
                reference=data['replication']['groups'][stage.split('-')[1]]['scores'][arm]
                key='total'
            assert reference=={key:sum(scores.values()),'complete':sum(x==k for x in scores.values())}
    ledger=read(LAB/'court.rows.json')
    assert len(ledger)==4*576
    for arm,g in data['court']['groups'].items():
        rows=[r for r in ledger if r['arm']==arm]
        assert len(rows)==576 and sum(r['assigned'] for r in rows)==192
        assert abs(fmean(r['quality'] for r in rows)-g['quality'])<1e-12
        for metric in ('attempt','altered','unresolved'):
            assert sum(r[metric] for r in rows)==g[metric]
    print('Verified protocol hashes, story totals, court summaries and 4096 demand sequences.')

def main():
    if not __debug__:raise SystemExit('Remove -O and PYTHONOPTIMIZE to enable integrity checks.')
    p=argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--stats',action='store_true',help='require the archive and recompute all inference with NumPy')
    mode.add_argument('--summary',action='store_true',help='check only the source tree and result summaries')
    args=p.parse_args()
    summary()
    if args.summary:return
    manifest=ROOT/'manifest.sha256'
    if not (LAB/'records').exists():
        if args.stats or manifest.exists():raise SystemExit('Missing replay records. Download '+URL)
        print('Source checks only. For full offline replay download '+URL)
        return
    if manifest.exists():
        files=manifest.read_text(encoding='utf-8').splitlines()
        for line in files:
            h,name=line.split('  ',1)
            hashed(name,h)
        print('Verified',len(files),'manifest entries.')
    records=list((LAB/'records').glob('*/**/*.json'))
    assert len(records)==23301,len(records)
    from lab.replay import replay
    from lab import audit,capacity
    replay()
    assert audit.inspect()==read(LAB/'audit.json')
    assert capacity.summarize()==read(LAB/'capacity.json')
    print('Verified 23301 archived responses, individual decisions, public answers and fixed-draft allocation.')
    if args.stats:
        try:
            from lab import full,window
        except ModuleNotFoundError as e:
            if e.name=='numpy':raise SystemExit('Install numpy==2.1.3 with Python 3.10–3.13 for --stats.') from e
            raise
        assert full.summarize()==read(LAB/'results.json')
        assert window.analyze()==read(LAB/'window.json')
        print('Verified paired estimates, comparison families, rolling credits and estimated charges.')

if __name__=='__main__':main()
