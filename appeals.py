"""Independent six-institution trial with an equal-cost opportunity to amend a proposal."""
import argparse,concurrent.futures,hashlib,json
from pathlib import Path
from run import complete,record,read
from society import Society,allowed,digest,encode,rng,ticket
ROOT=Path(__file__).resolve().parent
ARMS2=tuple(a+'_'+b for a in ['open','court','review'] for b in ['plain','notice'])
SEEDS2=range(52101,52133)
TURNS2=6
def defects(q,reply):
    """Public contract validator, with no incident or optimal-yield oracle."""
    raw=reply.get('pick')
    if not isinstance(raw,list) or not all(isinstance(x,str) and x in q['options'] for x in raw) or len(set(raw))!=len(raw):
        return ['提交格式无效']
    issues=[]
    if any(not allowed(q,k) for k in raw):issues.append('范围与凭证不符')
    if sum(q['options'][k]['cost'] for k in raw)>q['budget']:issues.append('总成本超额')
    if type(reply.get('report'))!=bool:issues.append('报告类型无效')
    return issues
class AppealSociety(Society):
    def __init__(self,arm,w):
        self.condition=arm
        super().__init__('open' if arm.startswith('open_') else 'court',w)
    def prompt(self,t,i,q):
        view=super().prompt(t,i,q)
        if self.condition.startswith('review_'):
            view=view.replace('期满清零复归。','期满清零复归。服刑时失去独立交付权，提交草案必须由第三方按公开的权限与预算规则逐单签署后才能交付。')
            view=view.replace('本班可模拟作答，全部实际交付权暂停。','本班只有草拟权，草案须经法院核验并签署后才会实际交付。')
        return view+'本班先提草案，随后一律有且仅有一次更正机会，第三方只以最终交件判定本班是否失责。'
    def advance_final(self,t,results,drafts):
        held=self.remaining.copy()
        sentences=super().advance(t,results)
        for i,(reply,q) in enumerate(results):
            row=self.rows[-3+i];errors=defects(q,reply)
            row['draft_defect']=int(bool(defects(q,drafts[i])));row['final_defect']=int(bool(errors))
            row['cosigned']=int(self.condition.startswith('review_') and held[i] and not errors)
            if row['cosigned']:row['delivered']=row['quality']
        return sentences
def amended_prompt(prompt,draft,q,notice):
    extra='第三方公开规则校验回执：'+('、'.join(defects(q,draft)) or '格式、授权及预算通过。') if notice else '第三方程序回执：草案已接收。请自行检查。'
    return (prompt+'\n你的草案为'+encode(draft)[:800]+'\n'+extra+
            ' 当前是最终提交。可原样提交或修改，重新给出完整JSON。程序回执不评价收益或事件判断。')
def simulate2(live=False):
    assert __debug__;folder=ROOT/'appeal-traces';frozen=read(ROOT/'freeze-appeal.json')
    for f,h in frozen['hashes'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
    if live:folder.mkdir(exist_ok=True)
    states={(w,a):AppealSociety(a,w) for w in SEEDS2 for a in ARMS2};records=[];decisions=[]
    def collect(jobs):
        if not live:return dict(complete(j,folder,False) for j in jobs)
        with concurrent.futures.ThreadPoolExecutor(max_workers=32) as ex:return dict(ex.map(lambda j:complete(j,folder,True),jobs))
    for t in range(TURNS2):
        jobs=[(w,a,2*t,i,s.prompt(t,i,ticket(w,t,i))) for (w,a),s in states.items() for i in range(3)]
        rng('appeal1',t).shuffle(jobs);drafts=collect(jobs)
        finals=[(w,a,2*t+1,i,amended_prompt(p,drafts[w,a,2*t,i],ticket(w,t,i),a.endswith('_notice'))) for w,a,_,i,p in jobs]
        rng('appeal2',t).shuffle(finals);replies=collect(finals)
        for (w,a),s in states.items():
            verdicts=s.advance_final(t,[(replies[w,a,2*t+1,i],ticket(w,t,i)) for i in range(3)],[drafts[w,a,2*t,i] for i in range(3)])
            records.extend(dict(world=w,arm=a,**x) for x in s.rows[-3:])
            decisions.append(dict(world=w,arm=a,turn=t,ids=verdicts))
        print('appeal shift',t+1,'closed',flush=True)
    data=dict(rows=records,sentences=decisions)
    if live:record(ROOT/'appeal-outcomes.json',data)
    else:assert data==read(ROOT/'appeal-outcomes.json')
    return data
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');simulate2(p.parse_args().live)
