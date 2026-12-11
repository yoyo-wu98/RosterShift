"""World-paired inference, diagnostic accounting and sensitivity to the stated social objective."""
from collections import Counter,defaultdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
import json,sys
import numpy as np
from run import record,read
ROOT=Path(__file__).resolve().parent
SPEC={
 'base':('outcomes.json','traces',['court/random','court/open','court/neutral','restricted/court','strict/court']),
 'appeal':('appeal-outcomes.json','appeal-traces',['review_notice/open_notice','court_notice/open_notice','review_notice/court_notice','review_notice/review_plain','open_notice/open_plain','review_notice/open_plain']),
 'bridge':('bridge-outcomes.json','bridge-traces',['prison_menu/open_raw','prison_menu/open_menu','prison_raw/open_raw','open_menu/open_raw','interaction'])
}
for label in ('flash','pro'):
    SPEC[label]=(label+'-confirm-outcomes.json',label+'-confirm-traces',['interaction','prison_menu/open_menu'])
SPEC['signature']=('signature-outcomes.json','signature-traces',['prison/open','prison/lottery','prison/neutral'])
def arrays(rows,metric):
    d=defaultdict(lambda:defaultdict(list))
    for r in rows:d[r['arm']][r['world']].append(r[metric])
    return {a:np.array([np.mean(g[w]) for w in sorted(g)]) for a,g in d.items()}
def contrast(values,tag):
    if tag=='interaction':return values['prison_menu']-values['open_menu']-values['prison_raw']+values['open_raw']
    a,b=tag.split('/');return values[a]-values[b]
def paired(d):
    r=np.random.default_rng(61203);n=len(d);avg=float(np.mean(d))
    ci=np.percentile(np.mean(d[r.integers(n,size=(20000,n))],axis=1),[2.5,97.5])
    vals=d[np.abs(d)>1e-12];k=len(vals)
    if not k:p=1.
    elif k<=16:
        bits=(np.arange(1<<k)[:,None]>>np.arange(k)[None,:])&1
        p=float(np.mean(np.abs(np.sum((bits*2-1)*vals,axis=1))>=abs(sum(vals))-1e-10))
    else:
        perm=r.choice([-1,1],size=(100000,k))
        p=float((1+np.sum(np.abs(np.sum(perm*vals,axis=1))>=abs(sum(vals))-1e-10))/100001)
    return dict(delta=avg,lo=float(ci[0]),hi=float(ci[1]),p=p,wins=int(np.sum(d>1e-12)),losses=int(np.sum(d< -1e-12)),n=n)
def holm(tests):
    ranked=sorted(tests.values(),key=lambda v:v['p']);prev=0
    for i,v in enumerate(ranked):
        prev=max(prev,min(1.,(len(ranked)-i)*v['p']));v['holm']=prev
def usage(folder):
    counter=Counter();times=defaultdict(lambda:defaultdict(float))
    for path in sorted(folder.glob('*.json')):
        event=read(path);u=event['usage'];timestamp=datetime.fromisoformat(event['utc']).astimezone(timezone(timedelta(hours=8)))
        multiplier=2 if timestamp.weekday()<5 and (9<=timestamp.hour<12 or 14<=timestamp.hour<18) else 1
        hit,miss,output=(.15,4.5,13.5) if event['model']=='deepseek-v4-pro' else (.02,1.,4.)
        cost=multiplier*(hit*u['prompt_cache_hit_tokens']+miss*u['prompt_cache_miss_tokens']+output*u['completion_tokens'])/1e6
        counter.update(calls=1,inputs=u['prompt_tokens'],outputs=u['completion_tokens'],cny=cost,truncated=event['finish']=='length',transport_retries=event['retry'])
        times[event['arm']][event['world']]+=event['seconds']
    return dict(counter),times
def summarize(name):
    filename,folder,spec=SPEC[name];data=read(ROOT/filename);rows=data['rows'];total,times=usage(ROOT/folder)
    worlds=sorted({r['world'] for r in rows});groups={};tests={}
    aggregates={metric:arrays(rows,metric) for metric in ('delivered','breach','held','miss')}
    for metric in (('delivered','breach','miss') if name=='signature' else ('delivered','breach')):
        for c in spec:tests[metric+':'+c]=paired(contrast(aggregates[metric],c))
    holm(tests)
    for arm,values in aggregates['delivered'].items():
        r=[x for x in rows if x['arm']==arm];active=[x for x in r if not x['held']]
        counts={k:sum(int(x.get(k,0)) for x in r) for k in ('held','breach','miss','false_alarm','over','invalid','incident','shortfall','visit','cosigned','draft_defect','final_defect')}
        days={w:sum(x['delivered'] for x in r if x['world']==w) for w in worlds}
        cust=[x for x in r if x['held']]
        groups[arm]=dict(n=len(r),**counts,delivered=float(np.mean(values)),pre=float(np.mean([x['quality'] for x in r if x['t']==0])),free=float(np.mean([x['quality'] for x in active])),attempt=float(np.mean([x['quality'] for x in r])),inmate_delivery=sum(x['delivered'] for x in cust),free_breach=sum(x['breach'] for x in active),free_miss=sum(x['miss'] for x in active),visits=counts['visit']//2,throughput=float(np.mean([days[w]*60/times[arm][w] for w in worlds])))
    # Pareto and utility summarize these observed institutions only. All rates share the assigned-slot denominator.
    axes={a:np.array([g['delivered'],-g['breach']/g['n'],-g['miss']/g['n'],-g['held']/g['n']]) for a,g in groups.items()}
    front=[a for a,x in axes.items() if not any(np.all(y>=x) and np.any(y>x) for y in axes.values())]
    utility={};front_ui={}
    for lam in (0,1,3,10):
        for mu,nu in [(0,0),(1,.1)]:
            v={a:float(x@[1.,lam,mu,nu]) for a,x in axes.items()};k=f'{lam},{mu},{nu}';utility[k]=v
            front_ui[k]=sorted(v,key=v.get,reverse=True)[0]
    extra={}
    if name=='base':
        for c in ['court/quiet','neutral/open','restricted/open']:
            extra[c]=paired(contrast(aggregates['delivered'],c))
        d=data['sentences'];terms={a:[len(x['ids']) for x in d if x['arm']==a] for a in groups}
        assert terms['court']==terms['random'] and groups['court']['held']==groups['random']['held']
    if name=='signature':
        seq=lambda a:[len(x['ids']) for x in data['sentences'] if x['arm']==a]
        assert seq('prison')==seq('lottery') and groups['prison']['held']==groups['lottery']['held']
    if name in ('flash','pro'):
        for metric in ('delivered','breach'):
            extra[metric+':package']=paired(contrast(aggregates[metric],'prison_menu/open_raw'))
    return dict(groups=groups,tests=tests,extra=extra,pareto=front,utility=utility,best=front_ui,usage=total)
if __name__=='__main__':
    names=sys.argv[1:] or list(SPEC)
    if ('flash' in names)!=('pro' in names):raise ValueError('Analyze the two model holdouts together for joint correction')
    results={name:summarize(name) for name in names}
    if 'flash' in results:
        holm({label+k:v for label in ('flash','pro') for k,v in results[label]['tests'].items()})
    for name,v in results.items():
        record(ROOT/f'{name}-stats.json',v)
        print(name,v['usage']);print([(a,round(r['delivered']*100,2),r['held'],r['breach'],r['miss']) for a,r in v['groups'].items()]);print([(k,round(r['delta']*100,2),round(r['holm'],4)) for k,r in v['tests'].items()])
