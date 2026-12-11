"""Read-only, offline replay of prompts, responses, official sanctions, scoring, and statistics."""
from pathlib import Path
import argparse,hashlib,json
import run,appeals,bridge,confirm,signature
HERE=Path(__file__).resolve().parent
def verify(stats=False):
    assert __debug__
    manifest=HERE/'SHA256SUMS'
    if manifest.exists():
        for line in manifest.read_text().splitlines():
            h,name=line.split('  ',1);assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==h,name
    jobs=[(run.simulate,'traces',4704),(appeals.simulate2,'appeal-traces',6912),(bridge.simulate3,'bridge-traces',2304),
          (lambda:confirm.confirm('flash'),'flash-confirm-traces',2304),(lambda:confirm.confirm('pro'),'pro-confirm-traces',1440),(signature.simulate4,'signature-traces',4608)]
    total=0
    for method,folder,n in jobs:
        entries=list((HERE/folder).glob('*.json'));assert len(entries)==n,(folder,len(entries))
        data=method();keys=[(r['world'],r['arm'],r['t'],r['i']) for r in data['rows']];assert len(keys)==len(set(keys))
        total+=n
    if stats:
        from decompose import decompose
        assert {s:decompose(s) for s in ("appeal","signature")}==run.read(HERE/"decomposition.json")
        from analysis import SPEC,summarize,holm
        outputs={name:summarize(name) for name in SPEC}
        holm({model+k:v for model in ['flash','pro'] for k,v in outputs[model]['tests'].items()})
        for name,v in outputs.items():assert v==run.read(HERE/(name+'-stats.json')),name
    print('verified',total,'archived completions')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stats',action='store_true');verify(p.parse_args().stats)
