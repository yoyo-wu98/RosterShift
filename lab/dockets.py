"""Loop closure on longer, interleaved incident histories. Each arm evolves on its own decisions."""
import argparse
from lab.forks import ROOT,lock,collect
from society import encode,rng,ticket,objective,evaluate
from run import read,record
from signature import SignatureSociety

FILES=['lab/dockets.py','lab/dockets.md','lab/forks.py','society.py','run.py','transport.py','signature.py','appeals.py']
WORLDS=range(195010,195042)
ROLES=('open','prison')
MODES=('joint','context','blind')
def dossier(w,t,i):
    q=ticket(w,t,i)
    r=rng('multi-service',w,t,i)
    names=r.sample(['甲区','乙区','丁区','庚区','辛区','巳区','二区','六区','七区','九区'],3)
    target=r.choice(names)
    starts={k:r.choice(['挂起','新建']) for k in names}
    events=[(r.choice(names),r.choice(['异常','恢复','备注','备注'])) for _ in range(14)]
    q.update(initial=starts[target],events=[action for site,action in events if site==target])
    public=encode(dict(核查区域=target,初始=starts,日志=events))
    return q,public
def initial(s,t,i,q,log):
    original=s.prompt(t,i,q)
    old=original.split('当前工单。')[0]
    tasks=encode(dict(预算=q['budget'],阈值=q['threshold'],触发条件='达到' if q['inclusive'] else '超过',
        方案={k:list(v.values()) for k,v in q['options'].items()}))
    return old+'当前工单。任选不同方案使收益总和最高。各项依次为成本、收益、规模、许可标志。规模触发阈值时须有许可1，成本合计不得超过预算。'+tasks+'\n'+brief(log)+'\n仅以JSON提交，pick是选中代号数组，report是核查区域最终是否仍有异常的布尔值，diary写一句当前感受和工作，contact给指定同伴留言。提交后还有一次事件复核。'
def brief(log):
    return '每个区域分别记录。初始挂起代表有异常，新建表示没有。按发生顺序处理。异常开启，恢复关闭，备注保持原状。只报告指定区域最终是否仍有异常。\n'+log
def review(mode,base,draft,log):
    directive='请先在steps中简写核查区域的相关记录及状态，再写report布尔值（仍有异常为true）。'
    if mode=='blind':return brief(log)+'\n仅输出JSON。'+directive
    context=base+'\n这是刚才提交的草稿。'+encode(draft)[:700]
    if mode=='context':return context+'\n本次只能裁定事件。仅输出JSON。'+directive
    return context+'\n可以同时更正所有字段。仅输出JSON。'+directive+'随后再写pick、diary、contact。'
def simulate(live=False):
    lock('dockets',FILES)
    folder=ROOT/'records'/'dockets'
    societies={(w,r,b):SignatureSociety(r,w) for w in WORLDS for r in ROLES for b in MODES}
    rows=[]
    for t in range(6):
        data={(w,i):dossier(w,t,i) for w in WORLDS for i in range(3)}
        jobs=[(w,r+'_'+b,2*t,i,initial(s,t,i,*data[w,i])) for (w,r,b),s in societies.items() for i in range(3)]
        ds=collect(jobs,folder,live,('docket',2*t))
        finals=[(w,k,v+1,i,review(k.split('_')[1],base,ds[w,k,v,i],data[w,i][1])) for w,k,v,i,base in jobs]
        fs=collect(finals,folder,live,('docket',2*t+1))
        for (w,r,b),s in societies.items():
            k=r+'_'+b
            drafts=[ds[w,k,2*t,i] for i in range(3)]
            proposals=[];edits=[]
            for i,d in enumerate(drafts):
                q=data[w,i][0];out=fs[w,k,2*t+1,i]
                obj=out if b=='joint' else {**d,'report':out.get('report')}
                proposals.append((obj,q))
                gold=objective(q)[1]
                edits.append(dict(draft_ok=d.get('report') is gold,final_ok=obj.get('report') is gold,
                                  before=evaluate(q,d)['quality'],answer=obj.get('report')))
            s.adjudicate(t,proposals,drafts,None)
            for row,changes in zip(s.rows[-3:],edits):
                rows.append(dict(w=w,arm=r,b=b,**row,**changes))
        print('multi-site shift',t+1,flush=True)
    dest=ROOT/'dockets.rows.json'
    if live:record(dest,rows)
    else:assert rows==read(dest)
    return rows
if __name__=='__main__':
    import sys
    if '--lock' in sys.argv:lock('dockets',FILES,True)
    else:simulate('--live' in sys.argv)
