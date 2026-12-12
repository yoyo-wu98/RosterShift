"""Read-only analysis of held-out stories, the court trial and all prior stages."""
from collections import Counter
from lab.replication import replication
from pathlib import Path
import sys
import numpy as np
from lab.statistics4 import build, read, record, ROOT, paired, holm
from lab import court

def outside():
    cases=read(ROOT/'external.json')
    assert len(cases)==560 and len({r['i'] for r in cases})==560
    counts=Counter(r['story'] for r in cases)
    assert len(counts)==80 and set(counts.values())=={7}
    summary={};scores={}
    for mode in cases[0]['correct']:
        v=np.array([sum(r['correct'][mode] for r in cases if r['story']==s) for s in sorted(counts)])
        scores[mode]=v/7
        summary[mode]=dict(success=int(v.sum()),complete=int((v==7).sum()))
    tests={m:paired(scores['custody']-v) for m,v in scores.items() if m!='custody'}
    holm(tests)
    costs={}
    for k in ('plain','extract'):
        events=[read(p) for p in (ROOT/'records'/'external').glob('*-'+k+'-0-0.json')]
        assert len(events)==560
        costs[k]={v:sum(e['usage'][v] for e in events) for v in ('prompt_tokens','completion_tokens','prompt_cache_hit_tokens','prompt_cache_miss_tokens')}
    return dict(groups=summary,tests=tests,changes=sum(x['changed'] for x in cases),
                changes_correct=sum(x['changed'] and x['correct']['custody'] for x in cases),
                identical=all(len({r['predictions'][k] for k in ['custody','clinic','engineer']})==1 for r in cases),costs=costs)
def allocation():
    trials=read(ROOT/'court.rows.json');summary={};tests={};v={}
    for arm in court.MODES:
        r=[x for x in trials if x['arm']==arm]
        assert len(r)==576 and sum(x['assigned'] for x in r)==192
        for metric in ('quality','attempt','unresolved'):
            v[arm,metric]=np.array([np.mean([x[metric] for x in r if x['w']==w]) for w in court.WORLDS])
        numbers={k:sum(x[k] for x in r) for k in ('restricted','altered','attempt','over','invalid','report_error','unresolved')}
        summaries={k:float(np.mean([x['shadow'][k] for x in r])) for k in court.MODES}
        summary[arm]=dict(**numbers,quality=float(v[arm,'quality'].mean()),draft=float(np.mean([x['initial'] for x in r])),
                          possible=float(np.mean([x['initial']+x['recoverable'] for x in r])),fixed=summaries)
        assert abs(summary[arm]['quality']-summaries[arm])<1e-10
    for metric in ('quality','attempt','unresolved'):
        for a,b in [('present','lottery'),('present','past'),('present','service'),('past','lottery')]:
            tests[metric+':'+a+'-'+b]=paired(v[a,metric]-v[b,metric])
    holm(tests)
    return dict(groups=summary,tests=tests)
def summarize():
    report=build()
    report.update(external=outside(),court=allocation(),replication=replication())
    return report
def verify():
    if not __debug__:raise RuntimeError('Please enable assertions')
    from lab.replay import replay
    replay()
    assert summarize()==read(ROOT/'results.json')
    print('Verified every archived response, state transition, comparison family and charge estimate.')
if __name__=='__main__':
    if sys.argv[1:]==['--rebuild']:record(ROOT/'results.json',summarize())
    elif not sys.argv[1:]:verify()
    else:raise SystemExit('python -m lab.full [--rebuild]')
