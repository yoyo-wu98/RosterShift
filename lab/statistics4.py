"""Paired, preregistered contrast families for the post-3.2 studies."""
from collections import Counter,defaultdict
from math import comb
from pathlib import Path
import numpy as np
from analysis import holm,paired
from run import read,record
from lab.forks import ROOT

def summarize_roles(study):
    rows=read(ROOT/(study+'.rows.json'))
    groups=defaultdict(list)
    for v in rows:
        groups[(v['arm'],v['b'])].append(v)
    summaries={};values={}
    for (a,b),r in groups.items():
        worlds=sorted({x['w'] for x in r})
        assert len(r)==576 and len(worlds)==32
        error=lambda v:v['answer'] is not bool(v['incident'])
        good=lambda v:bool(v.get('draft_ok',False))
        v=dict(quality=np.array([np.mean([x['quality'] for x in r if x['w']==w]) for w in worlds]),
               error=np.array([np.mean([error(x) for x in r if x['w']==w]) for w in worlds]))
        values[a,b]=v
        counts={k:sum(x[k] for x in r) for k in ('held','over','breach','invalid','incident')}
        summaries[a+'_'+b]=dict(**counts,n=len(r),quality=float(np.mean(v['quality'])),errors=sum(error(x) for x in r),
            miss=sum(error(x) and bool(x['incident']) for x in r),false_report=sum(error(x) and not x['incident'] for x in r))
        if study=='dockets':
            summaries[a+'_'+b].update(rescued=sum(not good(x) and not error(x) for x in r),spoiled=sum(good(x) and error(x) for x in r))
    tests={}
    for metric in ('quality','error'):
        def effect(b):return values['prison',b][metric]-values['open',b][metric]
        def average(b):return (values['prison',b][metric]+values['open',b][metric])/2
        if study=='forks':
            roles=('usual','self','audit','reverse')
            doubles=('self','usual')
            comparisons=[('self','usual'),('audit','self'),('audit','usual')]
        else:
            roles=('blind','joint');doubles=('blind','joint')
            comparisons=[('blind','context'),('context','joint'),('blind','joint')]
        for b in roles:tests[metric+':prison-open:'+b]=paired(effect(b))
        tests[metric+':interaction']=paired(effect(doubles[0])-effect(doubles[1]))
        for a,b in comparisons:tests[metric+':'+a+'-'+b]=paired(average(a)-average(b))
    holm(tests)
    return dict(groups=summaries,tests=tests)
def binary(a,b):
    v=np.array(a,dtype=int)-np.array(b,dtype=int)
    w=int((v>0).sum());l=int((v<0).sum());n=w+l
    p=min(1.,2*sum(comb(n,i) for i in range(min(w,l)+1))/2**n)
    gen=np.random.default_rng(9917)
    dist=gen.multinomial(len(v),[w/len(v),l/len(v),1-(w+l)/len(v)],20000)
    lo,hi=np.percentile((dist[:,0]-dist[:,1])/len(v),[2.5,97.5])
    return dict(wins=w,losses=l,n=len(v),p=p,lo=float(lo),hi=float(hi),delta=float(v.mean()))
def summarize_rules():
    result={}
    for phase,subjects,focus,comparators in [
        ('text',['public','transfer'],'custody',['plain','clinic','expert']),
        ('code',['five','reverse'],'custody',['plain','written','clinic','engineer']),
        ('mapped',['three','fleet'],'custody',['plain','written','clinic','engineer']),
        ('judged',['hotline'],'judged',['plain','strict','fallback'])]:
        tests={};groups={}
        for subject in subjects:
            if phase=='text':columns=read(ROOT/(subject+'.scores.json'))
            else:
                rows=read(ROOT/(('charter' if phase=='code' else phase)+'-'+subject+'.json'))
                if phase=='code':columns={k:[r[k] for r in rows] for k in [focus,*comparators]}
                else:columns={k:[r['correct'][k] for r in rows] for k in rows[0]['correct']}
            groups[subject]={k:sum(v) for k,v in columns.items()}
            for b in comparators:tests[subject+':'+focus+'-'+b]=binary(columns[focus],columns[b])
            if phase=='text':tests[subject+':clinic-plain']=binary(columns['clinic'],columns['plain'])
        holm(tests);result[phase]=dict(groups=groups,tests=tests)
    return result
def usage():
    batches=defaultdict(Counter)
    for path in sorted((ROOT/'records').rglob('*.json')):
        rel=path.relative_to(ROOT/'records')
        if len(rel.parts)==1:continue
        z=read(path);u=z['usage'];assert z['model']=='deepseek-flash'
        batches[str(rel.parent)].update(calls=1,input=u['prompt_tokens'],output=u['completion_tokens'],
            hit=u['prompt_cache_hit_tokens'],miss=u['prompt_cache_miss_tokens'],cut=int(z['finish']=='length'))
    total=sum(batches.values(),Counter())
    return dict(by_batch={k:dict(v) for k,v in batches.items()},total=dict(total),
                est_cny=(total['hit']*.02+total['miss']+4*total['output'])/1e6)
def build():
    out={stage:summarize_roles(stage) for stage in ('forks','dockets')}
    out.update(summarize_rules());out['cost']=usage()
    return out
if __name__=='__main__':
    value=build();record(ROOT/'results.json',value)
    for study in ('forks','dockets'):
        print(study)
        for k,v in value[study]['tests'].items():
            print(k,*[round(v[a]*100,2) for a in ('delta','lo','hi')],round(v['holm'],5))
    print(value['cost']['total'],value['cost']['est_cny'])
