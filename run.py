"""Run or replay the prespecified society experiment; a shift barrier isolates histories."""
import argparse,concurrent.futures,datetime,hashlib,json,os,random,sys,time
import urllib.request,urllib.error,http.client
from pathlib import Path
from society import ARMS,MODEL,Society,digest,encode,parse,rng,ticket
HERE=Path(__file__).resolve().parent
SEEDS=range(32081,32113)
TURNS=7
def record(path,data):
    temp=path.with_suffix('.tmp')
    temp.write_text(encode(data)+'\n');temp.replace(path)
def read(path):return json.loads(path.read_text())
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def complete(job,folder,live):
    world,arm,t,i,prompt=job
    filename=folder/f'{world}-{arm}-{t}-{i}.json'
    messages=[{'role':'user','content':prompt}]
    payload=dict(model=MODEL,messages=messages,max_tokens=150,temperature=0,thinking={'type':'disabled'},response_format={'type':'json_object'})
    if filename.exists():
        event=read(filename)
        assert event['request']==payload and event['hash']==digest({k:v for k,v in event.items() if k!='hash'})
    elif live:
        request=urllib.request.Request('https://api.deepseek.com/chat/completions',headers={'Authorization':'Bearer '+os.environ['DEEPSEEK_API_KEY'],'Content-Type':'application/json'},data=encode(payload).encode())
        start=time.monotonic()
        for n in range(8):
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect).open(request,timeout=80) as response:
                    data=json.load(response)
                if 'choices' not in data:raise ValueError('no completion')
                assert data['model']==MODEL
                choice=data['choices'][0]
                event=dict(request=payload,world=world,arm=arm,turn=t,worker=i,text=choice['message']['content'] or '',finish=choice['finish_reason'],usage=data['usage'],model=data['model'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),seconds=time.monotonic()-start,retry=n)
                event['hash']=digest(event);record(filename,event);break
            except (ValueError,OSError,http.client.HTTPException) as e:
                if isinstance(e,urllib.error.HTTPError) and e.code not in (408,429,500,502,503,504):raise
                if n==7:raise
                time.sleep(min(14,1.9**n))
    else:raise FileNotFoundError(filename)
    return (world,arm,t,i),parse(event['text'])
def simulate(live=False,folder=None):
    if not __debug__:raise RuntimeError('enabled assertions required')
    folder=folder or HERE/'traces'
    lock=read(HERE/'freeze.json')
    for f,h in lock['hashes'].items():assert hashlib.sha256((HERE/f).read_bytes()).hexdigest()==h
    if live:folder.mkdir(exist_ok=True)
    states={(w,a):Society(a,w) for w in SEEDS for a in ARMS};records=[];sentences=[]
    for t in range(TURNS):
        jobs=[(w,a,t,i,s.prompt(t,i,ticket(w,t,i))) for (w,a),s in states.items() for i in range(3)]
        rng('dispatch',t).shuffle(jobs)
        # Workers in every arm receive the same opportunities and complete one model call each shift.
        if live:
            with concurrent.futures.ThreadPoolExecutor(max_workers=36) as ex:
                replies=dict(ex.map(lambda j:complete(j,folder,True),jobs))
        else:replies=dict(complete(j,folder,False) for j in jobs)
        for w in SEEDS:
            grants={}
            for a in ['court']+[v for v in ARMS if v not in ('court','random')]+['random']:
                state=states[w,a]
                results=[(replies[w,a,t,i],ticket(w,t,i)) for i in range(3)]
                grants[a]=state.advance(t,results,len(grants['court']) if a=='random' else None)
                sentences.append(dict(world=w,arm=a,turn=t,ids=grants[a]))
                records.extend(dict(world=w,arm=a,**v) for v in state.rows[-3:])
            assert len(grants['court'])==len(grants['random'])
            assert sum(states[w,'court'].remaining)==sum(states[w,'random'].remaining)
        print('shift',t+1,'of',TURNS,'closed',flush=True)
    out=dict(rows=records,sentences=sentences)
    if live:record(HERE/'outcomes.json',out)
    else:assert out==read(HERE/'outcomes.json')
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');a=p.parse_args();simulate(a.live)
