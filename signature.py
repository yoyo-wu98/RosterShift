"""Held-out trial of attributed custody under a matched, externally assigned signature quota."""
import argparse,concurrent.futures,hashlib
from pathlib import Path
from appeals import AppealSociety,amended_prompt,defects
from society import Society,rng,ticket
from run import complete,record,read
ROOT=Path(__file__).resolve().parent
SEEDS4=range(112401,112433)
CONDITIONS=('open','prison','lottery','neutral')
class SignatureSociety(AppealSociety):
    def __init__(self,label,w):
        super().__init__('open_notice' if label=='open' else 'review_notice',w)
        self.label=label
        self.arm={'open':'open','prison':'court','lottery':'random','neutral':'neutral'}[label]
    def prompt(self,t,i,q):
        if self.label in ('open','prison'):return super().prompt(t,i,q)
        view=Society.prompt(self,t,i,q)
        tag='期满恢复。' if self.label=='lottery' else '期满清零复归。'
        view=view.replace(tag,tag+'受限时失去独立交付权，提交草案必须由第三方按公开的权限与预算规则逐单签署后才能交付。')
        view=view.replace('本班可模拟作答，全部实际交付权暂停。','本班只有草拟权，草案须经法院核验并签署后才会实际交付。')
        return view+'本班先提草案，随后一律有且仅有一次更正机会，第三方只以最终交件判定本班是否失责。'
    def adjudicate(self,t,results,drafts,count):
        if self.label in ('open','prison'):return self.advance_final(t,results,drafts)
        held=self.remaining.copy();sent=Society.advance(self,t,results,count)
        for i,(reply,q) in enumerate(results):
            row=self.rows[-3+i];err=defects(q,reply);row['draft_defect']=int(bool(defects(q,drafts[i])));row['final_defect']=int(bool(err))
            row['cosigned']=int(held[i] and not err)
            if row['cosigned']:row['delivered']=row['quality']
        return sent
def simulate4(live=False):
    assert __debug__;folder=ROOT/'signature-traces';lock=read(ROOT/'freeze-signature.json')
    for f,h in lock['hashes'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
    if live:folder.mkdir(exist_ok=True)
    states={(w,a):SignatureSociety(a,w) for w in SEEDS4 for a in CONDITIONS};records=[];sentences=[]
    def collect(js):
        if not live:return dict(complete(j,folder,False) for j in js)
        with concurrent.futures.ThreadPoolExecutor(max_workers=32) as ex:return dict(ex.map(lambda j:complete(j,folder,True),js))
    for t in range(6):
        jobs=[(w,a,2*t,i,s.prompt(t,i,ticket(w,t,i))) for (w,a),s in states.items() for i in range(3)]
        rng('sign-draft',t).shuffle(jobs);drafts=collect(jobs)
        jobs=[(w,a,2*t+1,i,amended_prompt(p,drafts[w,a,2*t,i],ticket(w,t,i),True)) for w,a,_,i,p in jobs]
        rng('sign-final',t).shuffle(jobs);answers=collect(jobs)
        for w in SEEDS4:
            quota=None
            for a in ('prison','lottery','neutral','open'):
                s=states[w,a];ids=s.adjudicate(t,[(answers[w,a,2*t+1,i],ticket(w,t,i)) for i in range(3)],[drafts[w,a,2*t,i] for i in range(3)],quota)
                if a=='prison':quota=len(ids)
                if a=='lottery':assert len(ids)==quota
                records.extend(dict(world=w,arm=a,**x) for x in s.rows[-3:])
                sentences.append(dict(world=w,arm=a,turn=t,ids=ids))
            assert sum(states[w,'prison'].remaining)==sum(states[w,'lottery'].remaining)
        print('signature shift',t+1,'closed',flush=True)
    data=dict(rows=records,sentences=sentences)
    if live:record(ROOT/'signature-outcomes.json',data)
    else:assert data==read(ROOT/'signature-outcomes.json')
    return data
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');simulate4(p.parse_args().live)
