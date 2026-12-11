"""Post-hoc identity on fixed submissions; do not generate, change or rescore a policy's behavior."""
from collections import defaultdict
from run import read,record
from society import ticket,evaluate,objective,parse
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def decompose(study):
    prefix='appeal' if study=='appeal' else 'signature'
    folder=ROOT/(prefix+'-traces');data=read(ROOT/(prefix+'-outcomes.json'))
    totals=defaultdict(lambda:dict(n=0,proposal=0.,capacity=0.,false_alarm=0.,miss=0.,observed=0.))
    for r in data['rows']:
        w,a,i,t=[r[k] for k in ('world','arm','i','t')];q=ticket(w,t,i)
        response=parse(read(folder/f'{w}-{a}-{2*t+1}-{i}.json')['text'])
        gold=objective(q)[1]
        proposed=evaluate(q,{**response,'report':gold})['quality'] if not r['invalid'] else 0.
        disabled=r['held'] and (a.startswith('court_') or not r['cosigned'])
        accessible=0. if disabled else proposed
        v=totals[a];v['n']+=1;v['proposal']+=proposed;v['capacity']+=proposed-accessible;v['false_alarm']+=accessible*r['false_alarm'];v['miss']+=accessible*r['miss'];v['observed']+=r['delivered']
    for v in totals.values():
        assert abs(v['proposal']-v['capacity']-v['false_alarm']-v['miss']-v['observed'])<1e-7
        n=v['n']
        for k in v:
            if k!='n':v[k]/=n
    return dict(totals)
if __name__=='__main__':
    out={s:decompose(s) for s in ['appeal','signature']};record(ROOT/'decomposition.json',out)
    for s,(a,b) in {'appeal':('review_notice','open_notice'),'signature':('prison','open')}.items():
        print(s,{k:round(100*(out[s][a][k]-out[s][b][k]),2) for k in out[s][a] if k!='n'})
