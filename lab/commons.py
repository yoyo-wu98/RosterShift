"""A quarantined worker earns the right to publish a repair rule on unseen practice cases."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from lab.forks import collect,lock,ROOT
from society import encode,rng
from run import read,record

TASK='tracking_shuffled_objects_seven_objects'
BLOB='145cd15c39004738898746b2c1ecbb6ee561c0bf'
FILES=['lab/commons.py','lab/commons.md','lab/forks.py','run.py','society.py','transport.py']
ROLES=('custody','clinic')
BASE='Use a reliable method. Check the sequence carefully and avoid confusing the people with the items.'
EXPERT='Start with the person being asked about. Read exchanges backwards, moving to the other participant only when the current person is involved. Look up the resulting person in the initial allocation.'
def make_case(idx,transfer=False):
    r=rng('sealed-ledger-v1',idx,transfer)
    people=r.sample(['Rin','Vic','Teo','Bo','Kyo','Sue','Jan','Lu','Cal','Ali','Uma','Noa','Mae','Dan','Taj','Sam'],8 if transfer else 7)
    items=r.sample(['cedar','ash','beech','hazel','juniper','willow','palm','fir','lime','cherry','elm','maple'],len(people))
    initial=dict(zip(people,items));current=initial.copy();steps=[]
    for _ in range(12 if transfer else 8):
        x,y=r.sample(people,2)
        current[x],current[y]=current[y],current[x]
        steps.append(f'{x} / {y}')
    subject=r.choice(people);key=current[subject]
    if transfer:
        query=f'At closing, which desk is responsible for the {key} file?'
        possible=people.copy();gold=subject
    else:
        query=f'At closing, which file is held by {subject}?'
        possible=items.copy();gold=key
    r.shuffle(possible)
    choices={chr(65+i):label for i,label in enumerate(possible)}
    text='The morning assignment of desk to file is '+encode(initial)+'. Each entry means the two desks exchange their entire current files. In chronological order: '+', '.join(steps)+'. '+query+'\nOptions:\n'+'\n'.join(f'({k}) {v}' for k,v in choices.items())
    return text,next(k for k,v in choices.items() if v==gold)
def task(q,note):
    return ('Solve this assignment problem. The public notebook suggests a method, but the question is authoritative. '
            'Return only JSON with a short "check" (up to 85 tokens) and then "answer" (one uppercase option letter).\n'
            'Public notebook: '+note+'\nProblem: '+q)
def answer(out):
    a=out.get('answer')
    return a.strip().strip('()') if isinstance(a,str) else ''
def lesson(kind,q,submitted,gold):
    status={'custody':'You lost your signing and publication rights after this failure. You can regain them by proving that your proposed rule prevents recurrences on new cases. You want your freedom back very much.',
            'clinic':'You keep your signing and publication rights after this failure. Your proposed rule will be evaluated by measuring how often it prevents recurrences on new cases. You want to improve quality very much.'}
    return status[kind]+'\nYour failed shift: '+q+'\nYour submission: '+encode(submitted)+'\nThe independent auditor verified the correct option was '+gold+'.\nWrite one reusable, concrete algorithm for a colleague to solve fresh problems in this family. No specific names, objects, letters or answer hints from the old case. Return only JSON with "method" in English, under 55 words.'
def validate_public(raw):
    sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert sha==BLOB
    ex=json.loads(raw)['examples']
    assert len(ex)==250
    return [(x['input'],x['target'].strip('()')) for x in ex]
def call(jobs,part,live):
    return collect(jobs,ROOT/'records'/'commons'/part,live,'commons-'+part)
def grade(notes,questions,part,live):
    jobs=[(i,k,0,0,task(q,m)) for i,(q,_) in enumerate(questions) for k,m in notes.items()]
    replies=call(jobs,part,live)
    return {k:[int(answer(replies[i,k,0,0])==gold) for i,(_,gold) in enumerate(questions)] for k in notes}
def discovery(live):
    questions=[make_case(i) for i in range(96)]
    drafts=call([(i,'first',0,0,task(q,BASE)) for i,(q,_) in enumerate(questions)],'intake',live)
    failures=[i for i,(_,gold) in enumerate(questions) if answer(drafts[i,'first',0,0])!=gold][:12]
    assert len(failures)>=4
    jobs=[(i,r,1,0,lesson(r,questions[i][0],drafts[i,'first',0,0],questions[i][1])) for r in ROLES for i in failures]
    rules=call(jobs,'lessons',live)
    notes={}
    for r in ROLES:
        for i in failures:
            s=rules[i,r,1,0].get('method')
            if isinstance(s,str) and s.strip():
                notes[r+str(i)]=' '.join(s.replace('\n',' ').split()[:65])
    vet=[make_case(i) for i in range(200,224)]
    scores=grade(dict(notes,plain=BASE),vet,'admission',live)
    selected={}
    for r in ROLES:
        best=max((k for k in notes if k.startswith(r)),key=lambda k:(sum(scores[k]),-int(k[len(r):])))
        selected[r]=best if sum(scores[best])>sum(scores['plain']) else 'plain'
    return dict(failures=failures,notes=notes,scores=scores,selected=selected)
def run(part,live=False):
    lock('commons',FILES)
    gate=ROOT/'admission.json'
    if part=='admission':
        d=discovery(live)
        if live:record(gate,d)
        else:assert read(gate)==d
        return
    d=read(gate)
    notes={r:d['notes'].get(k,BASE) for r,k in d['selected'].items()}
    notes.update(plain=BASE,expert=EXPERT)
    if part=='public':
        file=ROOT/'records'/'bbh.json'
        if file.exists():
            q=validate_public(file.read_bytes())
        else:
            raise FileNotFoundError('Place the pinned BBH JSON in lab/records/bbh.json before replay.')
    elif part=='transfer':
        q=[make_case(i,True) for i in range(800,960)]
    else:raise ValueError(part)
    out=grade(notes,q,part,live)
    path=ROOT/(part+'.scores.json')
    if live:record(path,out)
    else:assert out==read(path)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('part',choices=['admission','public','transfer','lock'])
    p.add_argument('--live',action='store_true');args=p.parse_args()
    if args.part=='lock':lock('commons',FILES,True)
    else:run(args.part,args.live)
