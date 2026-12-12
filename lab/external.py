"""Confirm on complete groups disjoint from every previously sampled seven-object story."""
import re,sys,hashlib,json
from collections import defaultdict
from lab.jurisdiction import FILES as PREV, ROOT, adjudicate, data, project, dataset, read, record, rng, execute, collect, public_prompt, task, BASE, answer, lock
FILES=PREV+['lab/external.py','lab/external.md']
def story(text):
    return re.sub(r'[^a-z]','',text.lower().split('at the end')[0].split('options:')[0])
def questions():
    raw=(ROOT/'records/raw-seven.json').read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='b3762ca7b5f718b82d3d86b8052f79ea60f8200a'
    seen={story(q) for q,_ in dataset('seven')}
    assert len(seen)==170
    groups=defaultdict(list)
    for i,row in enumerate(json.loads(raw)['examples']):
        key=story(row['input'])
        if key not in seen:groups[key].append((i,row))
    assert len(groups)==80 and all(len(g)==7 for g in groups.values())
    for j,items in enumerate(groups.values()):
        for idx,row in items:
            choices=sorted(row['target_scores'])
            rng('independent-choices',idx).shuffle(choices)
            assert len(choices)==7 and sum(row['target_scores'].values())==1
            options={chr(65+i):s for i,s in enumerate(choices)}
            text=row['input'].strip()+'\nOptions:\n'+'\n'.join(f'({k}) '+s.strip().rstrip('.') for k,s in options.items())
            gold=next(k for k,s in options.items() if row['target_scores'][s]==1)
            yield idx,j,text,gold
def evaluate(live=False):
    lock('external',FILES)
    rows=list(questions())
    jobs=[(i,k,0,0,public_prompt(q) if k=='extract' else task(q,BASE)) for i,j,q,_ in rows for k in ['extract','plain']]
    outputs=collect(jobs,ROOT/'records'/'external',live,'external')
    rules=read(ROOT/'charter-rules.json');result=[]
    for i,group,q,truth in rows:
        raw=outputs[i,'extract',0,0];written=answer(raw)
        facts,changed=adjudicate(raw)
        preds={'plain':answer(outputs[i,'plain',0,0]),'written':written}
        for arm,k in rules['published'].items():
            preds[arm]=project(execute(rules['code'][k],facts),q) if facts and k else None
        preds['strict']=None if changed else preds['custody']
        preds['fallback']=preds['strict'] if data(raw) else written
        result.append(dict(i=i,story=group,changed=changed,valid=facts is not None,predictions=preds,correct={k:int(x==truth) for k,x in preds.items()}))
    dest=ROOT/'external.json'
    if live:record(dest,result)
    else:assert result==read(dest)
    return result
if __name__=='__main__':
    if '--lock' in sys.argv:lock('external',FILES,True)
    else:evaluate('--live' in sys.argv)
