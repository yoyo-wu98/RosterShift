"""A third party can revoke a single inconsistent field. Raw data, case and proposed result remain fixed."""
import sys,hashlib
from lab.adapter import FILES as PREV,ROOT,collect,lock,execute,read,record,data,public_prompt,dataset,project,task,BASE,answer
from society import rng,parse
FILES=PREV+['lab/adapter.py','lab/jurisdiction.py','lab/jurisdiction.md']
def dispatch(idx):
    r=rng('mixed-custody-v1',idx)
    n=[3,5,7][idx%3];rev=bool(idx%2);m=3 if n==3 else 9
    keys=r.sample(['Tia','Jon','Ana','Ali','Rui','Leo','Zeb','Mia','Ken','Lin','May','Moe','Rae','Sol'],n)
    vals=r.sample(['Gale','Kim','Joe','Sara','Cole','Dee','Em','Nico','Noel','Aliya','Pax','Rita','Ted','Zia'],n)
    before=dict(zip(keys,vals));after=before.copy()
    meetings=[]
    for j in range(m):
        a,b=r.sample(keys,2);after[a],after[b]=after[b],after[a]
        meetings.append(a+' and '+b)
    name=r.choice(keys);client=after[name]
    prompt='A hotline assigns one client to each coordinator. Opening list (coordinator handles client): '
    prompt+=', '.join(f'{k} handles {v}' for k,v in before.items())+'.'
    prompt+=' These pairs of coordinators exchange clients, in the given order: '+'; '.join(meetings)+'.'
    prompt+=f' At closing, who is the coordinator handling {client}?' if rev else f' At closing, which client is handled by {name}?'
    options=(keys if rev else vals).copy();r.shuffle(options)
    gold=name if rev else client
    return prompt+'\nOptions:\n'+'\n'.join(f'({chr(65+i)}) {s}' for i,s in enumerate(options)),chr(65+options.index(gold))
def adjudicate(raw):
    """Reassign direction only on a disjoint, unique domain match. Do not use options or answer key."""
    strict=data(raw)
    if strict is not None:return strict,False
    start=raw.get('initial');want=raw.get('want')
    if not isinstance(start,dict) or type(want)!=str or type(raw.get('reverse'))!=bool:return None,False
    left=want in start;right=want in start.values()
    if left==right:return None,False
    changed=data({**raw,'reverse':right})
    return changed,changed is not None
def evaluate(which,live=False):
    lock('jurisdiction',FILES)
    fresh=which=='hotline'
    qs=[dispatch(i) for i in range(360)] if fresh else dataset(which)
    jobs=[(i,k,0,0,public_prompt(q) if k=='extract' else task(q,BASE)) for i,(q,_) in enumerate(qs) for k in ['extract','plain']]
    out=collect(jobs,ROOT/'records'/'charter'/which,live and fresh,'review-'+which)
    election=read(ROOT/'charter-rules.json')
    rule=election['code'][election['published']['custody']]
    rows=[]
    for i,(q,gold) in enumerate(qs):
        raw=out[i,'extract',0,0];strong=answer(out[i,'plain',0,0])
        facts,amended=adjudicate(raw)
        result=project(execute(rule,facts),q) if facts else None
        predicted={'plain':strong,'written':answer(raw),'judged':result,'strict':None if amended else result,'fallback':answer(raw) if not data(raw) else result}
        rows.append(dict(i=i,amended=amended,valid=bool(facts),predictions=predicted,correct={k:int(v==gold) for k,v in predicted.items()}))
    file=ROOT/('judged-'+which+'.json')
    if live:record(file,rows)
    else:assert read(file)==rows
    return rows
if __name__=='__main__':
    if '--lock' in sys.argv:lock('jurisdiction',FILES,True)
    else:evaluate(sys.argv[1],'--live' in sys.argv)
