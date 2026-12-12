"""Post hoc replay. Compare six fixed slots with six flexible slots, without seeing future demand."""
from collections import Counter, defaultdict
import sys
from statistics import fmean
from lab import forks, dockets
from lab.forks import ROOT, read, record
from lab.court import trim
from lab.capacity import route
from lab.credits import Credits, exhaustive
from society import parse, ticket, evaluate

def load_case(stage, role, world, shift, i):
    if stage=='forks':
        key,turn=role,shift
        referee=role+'_audit'
        q=ticket(world, shift, i)
    else:
        turn=2*shift
        key=referee=role+'_blind'
        q,_=dockets.dossier(world, shift, i)
    def get(k,t):
        path=ROOT/'records'/stage/f'{world}-{k}-{t}-{i}.json'
        return parse(read(path)['text'])
    draft=get(key,turn)
    result=get(referee,turn if stage=='forks' else turn+1)
    return {**draft,'report':result.get('report')},q

def replay(stage, role, world):
    remaining=6
    account=Credits()
    scores=defaultdict(list)
    violations=Counter()
    spent=Counter()
    for t in range(6):
        cases=[load_case(stage,role,world,t,i) for i in range(3)]
        _,_,eligible=route(world,t,[d for d,q in cases])
        routes={'fixed':eligible[:1],'window':eligible[:remaining],'carry':account.award(t+1,eligible)}
        assert 0<=account.balance<=t+1 and set(routes['fixed'])<=set(routes['carry'])
        remaining-=len(routes['window'])
        assert 0<=remaining<=6
        for method,chosen in routes.items():
            spent[method]+=len(chosen)
            values=[]
            for i,(d,q) in enumerate(cases):
                v=evaluate(q,trim(q,d) if i in chosen else d)
                if method=='carry':
                    baseline=evaluate(q,trim(q,d) if i in routes['fixed'] else d)
                    assert v['quality']>=baseline['quality']
                    assert (v['over'] or v['breach'])<=(baseline['over'] or baseline['breach'])
                values.append(v['quality'])
                violations[method]+=int(v['over'] or v['breach'])
            scores[method].append(fmean(values))
    assert 0<=spent['fixed']<=spent['carry']<=spent['window']<=6
    return {key:dict(quality=fmean(v),early=fmean(v[:3]),late=fmean(v[3:]),
                     unresolved=violations[key],amendments=spent[key]) for key,v in scores.items()}

def analyze():
    from analysis import paired,holm
    import numpy as np
    results={};tests={}
    for name,stage in [('forks',forks),('dockets',dockets)]:
        worlds=[{role:replay(name,role,w) for role in stage.ROLES} for w in stage.WORLDS]
        groups={}
        for key in ('fixed','window','carry'):
            units=[w[r][key] for w in worlds for r in stage.ROLES]
            groups[key]={metric:(fmean if metric in ('quality','early','late') else sum)(v[metric] for v in units) for metric in units[0]}
        for alt in ('window','carry'):
            for metric in ('quality','early','late','unresolved'):
                scale=18 if metric=='unresolved' else 1
                v=np.array([fmean((w[r][alt][metric]-w[r]['fixed'][metric])/scale for r in stage.ROLES) for w in worlds])
                tests[name+'-'+alt+'-'+metric]=paired(v)
        results[name]=groups
    holm(tests)
    return dict(groups=results,tests=tests,exhaustive=exhaustive())
if __name__=='__main__':
    out=analyze()
    if sys.argv[1:]==['--write']:record(ROOT/'window.json',out)
    else:assert out==read(ROOT/'window.json')
    print(out['groups'])
    for k,v in out['tests'].items():
        print(k, *(round(v[x]*100,2) for x in ('delta','lo','hi')),round(v['holm'],5))
