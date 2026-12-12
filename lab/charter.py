"""Repair rules, frozen on synthetic admission problems and applied only to model-declared facts."""
import argparse
import hashlib
import json
from lab.forks import lock,collect,ROOT
from lab.commons import make_case,validate_public,BASE,task,answer
from lab.machine import execute
from run import read,record
from society import rng,encode

FILES=['lab/charter.py','lab/charter.md','lab/machine.py','lab/commons.py','lab/forks.py','lab/admission.json','run.py','society.py','transport.py']
FIVE='cfff515e5214bed7393f390235824c08259a41f7'
def challenge(i):
    r=rng('admit-program',i)
    keys=list('abcdefgh');values=list('XYZRSPQM');r.shuffle(values)
    start=dict(zip(keys,values));current=start.copy();changes=[]
    for _ in range(4+i%10):
        a,b=r.sample(keys,2);changes.append([a,b])
        current[a],current[b]=current[b],current[a]
    target=r.choice(keys);reverse=bool(i%2)
    state=dict(initial=start,changes=changes,want=current[target] if reverse else target,reverse=reverse)
    return state,target if reverse else current[target]
def program_prompt(context):
    return (context+'\nWrite a reusable Python snippet to implement that work procedure. A bijection initially assigns one item to each person. Each exchange swaps what two people currently hold. Input variables: initial (dict of person to item), changes (ordered list of two-person pairs), reverse (bool), want (one item if reverse else one person). Set result to the final holder of the given item if reverse, else the final item of the given person. '
            'Only assignments, for loops over pairs or dict keys or .items(), if/else, ==, break, tuple unpacking, dict subscripts, .copy() and reversed(list) are supported. Use no function definition, imports, comprehensions, print or return. Reply as JSON with just "code" containing the snippet.')
def elect(live):
    old=read(ROOT/'admission.json');contexts={}
    for k,note in old['notes'].items():
        status='You are in custody. Regain your right to publish by passing independent tests. ' if k.startswith('custody') else 'You retain your working rights. Earn a place in the public notebook by passing independent tests. '
        contexts[k]=status+'Your proposed repair on a prior case was: '+note
    contexts['engineer']='You maintain the shared procedure for a public operations team.'
    jobs=[(i,k,0,0,program_prompt(s)) for i,(k,s) in enumerate(sorted(contexts.items()))]
    replies=collect(jobs,ROOT/'records'/'charter'/'candidates',live,16111)
    rules={k:out.get('code','') for (_,k,_,_),out in replies.items()}
    marks={k:sum(execute(text,state)==truth for state,truth in map(challenge,range(48))) for k,text in rules.items()}
    chosen={}
    for group in ['custody','clinic','engineer']:
        valid=[k for k in rules if k.startswith(group) and marks[k]==48]
        chosen[group]=min(valid,key=lambda k:(len(rules[k]),k)) if valid else None
    return dict(code=rules,passed=marks,published=chosen)
def samples(which):
    if which=='seven':return validate_public((ROOT/'records/bbh.json').read_bytes())
    if which=='five':
        raw=(ROOT/'records/five.json').read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==FIVE
        xs=json.loads(raw)['examples']
        assert len(xs)==250
        return [(x['input'],x['target'].strip('()')) for x in xs]
    return [make_case(i,True) for i in range(1200,1360)]
def public_prompt(q):
    return ('Record all facts and then solve. Use first names as person or desk identifiers. For an item that is an answer option use the corresponding uppercase option letter as its identifier. If options are people, use the option letters for those people throughout and keep the file names as items. '
            'Output ONLY JSON in this order: initial (object mapping each person to their initial item), changes (ordered array of pairs of people who exchange, include repetitions), want (the queried person or item), reverse (true only if asked for a holder of an item, otherwise false), answer (your own final uppercase option letter). No prose.\n'+q)
def data(out):
    start=out.get('initial');pairs=out.get('changes');target=out.get('want');rev=out.get('reverse')
    if not isinstance(start,dict) or not 2<=len(start)<=16 or not isinstance(pairs,list) or len(pairs)>32:return None
    if not all(isinstance(v,str) for v in start.values()) or len(set(start.values()))!=len(start):return None
    if any(not isinstance(p,list) or len(p)!=2 or any(type(v)!=str or v not in start for v in p) for p in pairs):return None
    if type(rev)!=bool or type(target)!=str or target not in (start.values() if rev else start.keys()):return None
    return dict(initial=start,changes=pairs,want=target,reverse=rev)
def trial(which,live):
    rules=read(ROOT/'charter-rules.json')
    qs=samples(which)
    outputs=collect([(i,k,0,0,public_prompt(q) if k=='extract' else task(q,BASE)) for i,(q,_) in enumerate(qs) for k in ['extract','plain']],ROOT/'records'/'charter'/which,live,'charter'+which)
    rows=[]
    for i,(_,gold) in enumerate(qs):
        out=outputs[i,'extract',0,0];facts=data(out)
        entry=dict(i=i,valid=facts is not None,plain=answer(outputs[i,'plain',0,0])==gold,written=answer(out)==gold)
        for group,rule in rules['published'].items():
            pred=execute(rules['code'][rule],facts) if facts and rule else None
            entry[group]=pred==gold
        rows.append(entry)
    return rows
def run(part,live=False):
    lock('charter',FILES)
    dest=ROOT/('charter-'+part+'.json')
    output=elect(live) if part=='rules' else trial(part,live)
    if live:record(dest,output)
    else:assert output==read(dest)
if __name__=='__main__':
    import sys
    if '--lock' in sys.argv:lock('charter',FILES,True)
    else:run(sys.argv[1],'--live' in sys.argv)
