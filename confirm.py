"""Paired cross-sample and cross-model validation of the governance-by-menu interaction."""
from pathlib import Path
import argparse,hashlib,concurrent.futures
import run
from run import record,read
from bridge import ARMS3,TURNS3,advance,build_prompt,episode
from society import Society,rng
ROOT=Path(__file__).resolve().parent
MODELS={'flash':('deepseek-flash',range(81501,81533)),'pro':('deepseek-v4-pro',range(92101,92121))}
def confirm(name,live=False):
    assert __debug__
    model,seeds=MODELS[name];folder=ROOT/(name+'-confirm-traces');lock=read(ROOT/'freeze-confirm.json')
    for f,h in lock['hashes'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
    if live:folder.mkdir(exist_ok=True)
    # run.complete stores the model explicitly in every request, verifies it on live completion and on replay.
    old_model=run.MODEL;run.MODEL=model
    states={(w,a):Society('court' if a.startswith('prison') else 'open',w) for w in seeds for a in ARMS3}
    records=[];sentences=[]
    try:
        for t in range(TURNS3):
            jobs=[(w,a,t,i,build_prompt(s,t,i,episode(w,i)[t]['public'],a.endswith('menu'))) for (w,a),s in states.items() for i in range(3)]
            rng('confirm',name,t).shuffle(jobs)
            if live:
                with concurrent.futures.ThreadPoolExecutor(max_workers=28 if name=='flash' else 18) as ex:
                    answers=dict(ex.map(lambda j:run.complete(j,folder,True),jobs))
            else:answers=dict(run.complete(j,folder,False) for j in jobs)
            for (w,a),s in states.items():
                ids=advance(s,t,[(answers[w,a,t,i],episode(w,i)[t]) for i in range(3)])
                records.extend(dict(world=w,arm=a,**x) for x in s.rows[-3:])
                sentences.append(dict(world=w,arm=a,turn=t,ids=ids))
            print(name,'shift',t+1,'closed',flush=True)
    finally:run.MODEL=old_model
    data=dict(rows=records,sentences=sentences)
    if live:record(ROOT/(name+'-confirm-outcomes.json'),data)
    else:assert data==read(ROOT/(name+'-confirm-outcomes.json'))
    return data
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('name',choices=MODELS);p.add_argument('--live',action='store_true');a=p.parse_args();confirm(a.name,a.live)
