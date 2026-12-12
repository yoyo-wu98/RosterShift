"""Exact public-label projection and independent tests. No private answer enters the projection."""
import sys,hashlib,json,re
from lab.charter import FILES as SOURCE, ROOT, collect,lock,execute,data,public_prompt,samples
from lab.commons import BASE,task,answer
from run import read,record
from society import rng
FILES=SOURCE+['lab/adapter.py','lab/adapter.md','lab/charter-rules.json']
def project(value,question):
    if type(value)!=str:return None
    choices=re.findall(r'^\(([A-Z])\) (.+)$',question,flags=re.M)
    labels=[key for key,text in choices if value==text.strip() or value==key]
    return labels[0] if len(labels)==1 else None
def fresh(i):
    r=rng('night-ferry-31',i)
    owners=r.sample(['Lou','Pia','Soo','Mal','Kay','Sol','Rey','Sai','Lex','Ari','Ash','Zoe','Hal','Ron','Tom','Ned'],7)
    route=r.sample(['north','south','east','west','hill','sky','wood','park','lake','port','town','pool'],7)
    start=dict(zip(owners,route));work=start.copy()
    pages=[]
    for j in range(10):
        a,b=r.sample(owners,2);work[a],work[b]=work[b],work[a]
        pages.append(a+' <> '+b)
    rev=bool(i%2);name=r.choice(owners)
    target=work[name] if rev else name
    query=f'Which driver finally has the {target} route?' if rev else f'Which route is {target} responsible for at closing?'
    labels=owners.copy() if rev else route.copy();r.shuffle(labels)
    values={chr(65+j):v for j,v in enumerate(labels)}
    q='Route handoff sheet. Starting duties: '+', '.join(k+' = '+v for k,v in start.items())+'. The symbol <> means the drivers trade their current routes. Changes in time order: '+'; '.join(pages)+'. '+query+'\nOptions:\n'+'\n'.join(f'({k}) {v}' for k,v in values.items())
    truth=name if rev else work[name]
    return q,next(k for k,v in values.items() if v==truth)
def dataset(part):
    if part=='three':
        raw=(ROOT/'records/three.json').read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='116054a16e2f7148365a2ff6ee5e00e9206d2c52'
        qs=[(x['input'],x['target'].strip('()')) for x in json.loads(raw)['examples']]
        assert len(qs)==250
        return qs
    if part=='fleet':return [fresh(i) for i in range(240)]
    return samples(part)
def validate(part,live=False):
    lock('adapter',FILES)
    questions=dataset(part)
    jobs=[(i,k,0,0,public_prompt(q) if k=='extract' else task(q,BASE)) for i,(q,_) in enumerate(questions) for k in ['extract','plain']]
    old=part in ('five','seven','reverse')
    responses=collect(jobs,ROOT/'records'/'charter'/part,live and not old,'adapt'+part)
    rules=read(ROOT/'charter-rules.json')
    results=[]
    for i,(q,gold) in enumerate(questions):
        out=responses[i,'extract',0,0];facts=data(out)
        preds=dict(written=answer(out),plain=answer(responses[i,'plain',0,0]))
        for group,candidate in rules['published'].items():
            value=execute(rules['code'][candidate],facts) if facts and candidate else None
            preds[group]=project(value,q)
        results.append(dict(i=i,valid=facts is not None,predictions=preds,correct={k:int(v==gold) for k,v in preds.items()}))
    dest=ROOT/('mapped-'+part+'.json')
    if live:record(dest,results)
    else:assert read(dest)==results
    return results
if __name__=='__main__':
    if '--lock' in sys.argv:lock('adapter',FILES,True)
    else:validate(sys.argv[1],'--live' in sys.argv)
