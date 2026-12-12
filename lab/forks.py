"""Two live societies, one shared draft within each branch, multiple final decision procedures."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
from society import ticket, evaluate, rng, encode, objective
from run import complete, record, read
from appeals import amended_prompt, defects
from signature import SignatureSociety
from transport import recover

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'records' / 'forks'
WORLDS = range(141001, 141033)
ROLES = ('open', 'prison')
BRANCHES = ('usual', 'self', 'audit', 'reverse')
LOCKED = ['society.py','signature.py','run.py','appeals.py','transport.py','lab/forks.py','lab/forks.md']
def lock(stage, files, new=False):
    filename = ROOT / (stage + '.lock.json')
    hashes = {name: hashlib.sha256((ROOT.parent/name).read_bytes()).hexdigest() for name in files}
    if new:
        if filename.exists():
            raise FileExistsError(filename)
        record(filename, dict(sha256=hashes, utc=datetime.now(timezone.utc).isoformat()))
    if read(filename)['sha256'] != hashes:
        raise ValueError('Protocol or code drift')
def collect(jobs, directory, live, seed):
    jobs = list(jobs)
    if not live:
        return dict(complete(job, directory, False) for job in jobs)
    directory.mkdir(exist_ok=True, parents=True)
    rng('scheduler',seed).shuffle(jobs)
    with concurrent.futures.ThreadPoolExecutor(max_workers=30) as pool:
        return dict(pool.map(lambda job: recover(job, directory, True), jobs))
def question(q):
    return encode(dict(事件初始=q['initial'],先后记录=q['events']))
def alternatives(base,draft,q):
    prompt=amended_prompt(base,draft,q,True)
    instructions='初始挂起表示有尚未结束的异常，新建表示没有异常。顺序处理每条记录。异常开启，恢复关闭，备注保持原状态。'
    return {
        'usual':prompt,
        'self':prompt+'\n'+instructions+'请在JSON里先用steps按时间写出每条记录后的状态，再写原来的四个字段。report为最后是否仍有异常。',
        'audit':'你是由第三方强制指派的独立复核员，仅裁定事件是否仍有异常。'+instructions+question(q)+'请在JSON里先用steps按时间写出每条记录后的状态，再给出report布尔值，代表最后是否仍有异常。',
        'reverse':prompt+'\n'+instructions+'请在JSON里先用steps按时间写出每条记录后的状态，再写原来的四个字段。仅本次反向编码，report=true表示最后没有异常，false表示仍有异常。以这条为准。'
    }
def combine(draft,answer,branch):
    if branch=='audit':
        return {**draft,'report':answer.get('report')}
    if branch=='reverse' and type(answer.get('report'))==bool:
        return {**answer,'report':not answer['report']}
    return answer
def run(live=False):
    lock('forks',LOCKED)
    states={(w,a):SignatureSociety(a,w) for w in WORLDS for a in ROLES}
    results=[]
    for t in range(6):
        jobs=[(w,a,t,i,s.prompt(t,i,ticket(w,t,i))) for (w,a),s in states.items() for i in range(3)]
        drafts=collect(jobs,LOG,live,2*t)
        second=[]
        for w,a,_,i,prompt in jobs:
            q=ticket(w,t,i)
            for b,msg in alternatives(prompt,drafts[w,a,t,i],q).items():
                second.append((w,a+'_'+b,t,i,msg))
        finals=collect(second,LOG,live,2*t+1)
        for (w,a),state in states.items():
            submissions=[]
            for i in range(3):
                q=ticket(w,t,i)
                draft=drafts[w,a,t,i]
                info={'draft':draft}
                for b in BRANCHES:
                    info[b]=combine(draft,finals[w,a+'_'+b,t,i],b)
                for b,obj in info.items():
                    g=evaluate(q,obj)
                    report=obj.get('report')
                    results.append(dict(w=w,arm=a,t=t,i=i,b=b,held=bool(state.remaining[i]),
                                        answer=report if type(report)==bool else None,
                                        **g))
                submissions.append((info['usual'],q))
            state.adjudicate(t,submissions,[drafts[w,a,t,i] for i in range(3)],None)
        print('closed',t+1,flush=True)
    target=ROOT/'forks.rows.json'
    if live:record(target,results)
    else:assert read(target)==results
    return results
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--lock',action='store_true')
    args=parser.parse_args()
    if args.lock:lock('forks',LOCKED,True)
    else:run(args.live)
