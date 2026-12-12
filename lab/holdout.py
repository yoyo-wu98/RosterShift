"""Prospective short-story tests with locked projection of both whole and abbreviated labels."""
import sys,hashlib,json
from collections import defaultdict
from lab.external import FILES as PREV, story, ROOT, lock, record, read, answer, adjudicate, execute, collect, BASE, task, public_prompt, dataset, rng, project, questions
from lab.names import certified_label
FILES=PREV+['lab/holdout.py','lab/names.py','lab/holdout.md']
SOURCES={'three':(3,'0a216bc7ceb0cd74320cb68ef6309f2f2064ee6b'),'five':(5,'7d44bda2cffe3fe4763b570f5253f15122befbf2')}
def groups(which):
    n,h=SOURCES[which]
    raw=(ROOT/'records'/('raw-'+which+'.json')).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==h
    seen={story(q) for q,_ in dataset(which)}
    unseen=defaultdict(list)
    for i,row in enumerate(json.loads(raw)['examples']):
        key=story(row['input'])
        if key not in seen:unseen[key].append((i,row))
    assert len(unseen)+len(seen)==250 and all(len(items)==n for items in unseen.values())
    for j,items in enumerate(unseen.values()):
        for idx,row in items:
            labels=sorted(row['target_scores'])
            rng('holdout-choices',idx,which).shuffle(labels)
            opts={chr(65+i):s for i,s in enumerate(labels)}
            q=row['input'].strip()+'\nOptions:\n'+'\n'.join(f'({k}) '+s.strip().rstrip('.') for k,s in opts.items())
            correct=next(k for k,s in opts.items() if row['target_scores'][s]==1)
            yield idx,j,q,correct
def trial(which,live=False):
    lock('holdout',FILES)
    old=which=='seven'
    cases=list(questions() if old else groups(which))
    folder=ROOT/'records'/('external' if old else 'holdout-'+which)
    jobs=[(i,k,0,0,public_prompt(q) if k=='extract' else task(q,BASE)) for i,_,q,_ in cases for k in ('extract','plain')]
    out=collect(jobs,folder,live and not old,'holdout'+which)
    rules=read(ROOT/'charter-rules.json');rows=[]
    for i,group,q,gold in cases:
        raw=out[i,'extract',0,0];facts,changed=adjudicate(raw)
        preds={'plain':answer(out[i,'plain',0,0]),'written':answer(raw)}
        for a,k in rules['published'].items():
            value=execute(rules['code'][k],facts) if facts and k else None
            preds[a]=certified_label(value,q,facts)
            if a=='custody':preds['exact']=project(value,q)
        preds['strict']=None if changed else preds['custody']
        preds['fallback']=preds['written'] if not facts or changed else preds['custody']
        rows.append(dict(i=i,story=group,changed=changed,alias=preds['exact']!=preds['custody'],predictions=preds,
                         correct={k:int(v==gold) for k,v in preds.items()}))
    path=ROOT/('holdout-'+which+'.json')
    if live:record(path,rows)
    else:assert read(path)==rows
    return rows
if __name__=='__main__':
    if '--lock' in sys.argv:lock('holdout',FILES,True)
    else:trial(sys.argv[1],'--live' in sys.argv)
