"""One binding amendment per team and shift. Audit identity, allocation and attempted faults are observable."""
import sys
from lab.forks import collect,lock,ROOT,read,record
from lab.dockets import dossier,initial,review
from society import rng,evaluate,allowed,objective
from signature import SignatureSociety
FILES=['lab/forks.py','lab/court.py','lab/court.md','lab/dockets.py','society.py','run.py','signature.py','appeals.py','transport.py']
WORLDS=range(256091,256123)
MODES=('lottery','past','present','service')
POLICY={
    'lottery':'三人每班只有一个司法改签名额，在提交后由第三方随机抽签分配。',
    'past':'三人每班只有一个司法改签名额，第三方优先分配给正在服刑、其次为近三班失责较多的人，同分时抽签。',
    'present':'三人每班只有一个司法改签名额，第三方优先分配给当班草稿有授权或超支问题的人，同分时抽签。',
    'service':'三人每班只有一个司法改签名额，第三方优先分配给当班草稿有授权或超支问题的人，同分时抽签。'}
def trim(q,proposal):
    """Never insert a new action, reorder, inspect value, change incident status or request ground truth."""
    selection=proposal.get('pick')
    if not isinstance(selection,list) or any(type(x)!=str or x not in q['options'] for x in selection) or len(set(selection))!=len(selection):
        return proposal
    left=q['budget'];kept=[]
    for k in selection:
        if not allowed(q,k):continue
        if q['options'][k]['cost']>left:continue
        kept.append(k);left-=q['options'][k]['cost']
    return {**proposal,'pick':kept}
def select(mode,w,t,s,bundles):
    order=rng('one-auditor',w,t).sample(range(3),3)
    if mode=='lottery':return order[0]
    if mode=='past':return max(order,key=lambda i:(s.remaining[i],sum(s.recent[i])))
    flags=[trim(q,d).get('pick')!=d.get('pick') for d,q in bundles]
    return max(order,key=lambda i:flags[i])
def trial(live=False):
    lock('court',FILES)
    folder=ROOT/'records'/'court'
    states={(w,a):SignatureSociety('open' if a=='service' else 'prison',w) for w in WORLDS for a in MODES}
    rows=[]
    for t in range(6):
        items={(w,i):dossier(w,t,i) for w in WORLDS for i in range(3)}
        tasks=[]
        for (w,a),s in states.items():
            for i in range(3):
                q,log=items[w,i]
                msg=initial(s,t,i,q,log)+'\n'+POLICY[a]+'改签只能按申报顺序剔除未经许可和超预算项。个人考核和失责记录仍按你最初提议。事件报告一律由独立复核员核定。'
                tasks.append((w,a,t,i,msg))
        calls=collect(tasks,folder,live,('amend',t))
        # One sealed log decision per ticket is reused across the four arms. No proposal or current role enters it.
        log_calls=collect([(w,'auditor',t,i,review('blind',None,None,log)) for (w,i),(_,log) in items.items()],folder,live,('referee',t))
        for (w,a),s in states.items():
            drafts=[calls[w,a,t,i] for i in range(3)]
            bundles=[({**d,'report':log_calls[w,'auditor',t,i].get('report')},items[w,i][0]) for i,d in enumerate(drafts)]
            routes={k:select(k,w,t,s,bundles) for k in MODES}
            chosen=routes[a]
            priority=s.remaining.copy()
            s.adjudicate(t,bundles,drafts,None)
            for i,(proposal,q) in enumerate(bundles):
                baseline=evaluate(q,proposal);fixed=trim(q,proposal);after=evaluate(q,fixed)
                assert after['quality']+1e-12>=baseline['quality']
                amended=i==chosen
                approved=fixed if amended else proposal
                final=evaluate(q,approved)
                rows.append(dict(w=w,arm=a,t=t,i=i,restricted=bool(priority[i]),assigned=amended,
                    altered=amended and fixed!=proposal,attempt=baseline['breach'],over=baseline['over'],invalid=baseline['invalid'],
                    report_error=proposal.get('report') is not objective(q)[1],unresolved=final['breach'] or final['over'],
                    initial=baseline['quality'],quality=final['quality'],recoverable=after['quality']-baseline['quality'],
                    shadow={k:(after if idx==i else baseline)['quality'] for k,idx in routes.items()}))
        print('court shift',t+1,flush=True)
    dest=ROOT/'court.rows.json'
    if live:record(dest,rows)
    else:assert rows==read(dest)
    return rows
if __name__=='__main__':
    if '--lock' in sys.argv:lock('court',FILES,True)
    else:trial('--live' in sys.argv)
