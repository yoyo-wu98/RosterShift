"""Retrospective allocation audit, keeping each team's drafts, history and reports fixed."""
from collections import defaultdict
from statistics import fmean
from lab.court import MODES, WORLDS, ROOT, trim, rng, read, record
from society import parse, ticket

def route(world, shift, drafts):
    """Tie-break defective drafts by count of retained entries. No outcome or benefit input."""
    priorities = {}
    for i, draft in enumerate(drafts):
        q = ticket(world, shift, i)
        for item in q['options'].values():
            del item['benefit']
        kept = trim(q, draft).get('pick')
        changed = kept != draft.get('pick')
        priorities[i] = (changed, len(kept) if changed else 0)
    order = rng('one-auditor', world, shift).sample(range(3), 3)
    ordinary = max(order, key=lambda i: priorities[i][0])
    by_count = max(order, key=priorities.get)
    eligible = [i for i in order if priorities[i][0]]
    return ordinary, by_count, eligible

def summarize():
    ledger = defaultdict(list)
    for row in read(ROOT / 'court.rows.json'):
        ledger[row['arm'],row['w'],row['t']].append(row)
    assert len(ledger)==4*32*6
    results = {}
    for arm in MODES:
        groups = defaultdict(list)
        spent = 0
        for w in WORLDS:
            balance = 6
            for t in range(6):
                rows = sorted(ledger[arm,w,t],key=lambda r:r['i'])
                assert [r['i'] for r in rows]==[0,1,2]
                raw = [parse(read(ROOT/'records'/'court'/f'{w}-{arm}-{t}-{i}.json')['text']) for i in range(3)]
                first,counted,eligible=route(w,t,raw)
                # All six credits are available at the beginning of the six-shift window.
                selected=eligible[:balance]
                balance-=len(selected)
                spent+=len(selected)
                assert 0<=balance<=6
                base=sum(r['initial'] for r in rows)
                gains=[r['recoverable'] for r in rows]
                assert min(gains)>=0
                for key in ('past','lottery','present'):
                    groups[key].append(sum(r['shadow'][key] for r in rows)/3)
                assert abs(3*groups['present'][-1]-base-gains[first])<1e-10
                groups['draft'].append(base/3)
                groups['bank'].append((base+sum(gains[i] for i in selected))/3)
                groups['two_per_shift'].append((base+sum(gains[i] for i in eligible[:2]))/3)
                groups['retained_count'].append((base+gains[counted])/3)
                # Oracle limits use realized outcomes only here, after selection has finished.
                for k in (1,2,3):
                    groups['ceiling_'+str(k)].append((base+sum(sorted(gains,reverse=True)[:k]))/3)
        results[arm]={key:fmean(seq) for key,seq in groups.items()}
        results[arm]['bank_spent']=spent
    old,new=results['past'],results['present']
    gap=new['present']-old['past']
    change_old=old['present']-old['past']
    change_new=new['present']-new['past']
    mean=(change_old+change_new)/2
    return dict(by_origin=results,contrast=dict(observed=gap,on_past=change_old,on_present=change_new,
                mean_route=mean,remainder=gap-mean))

if __name__=='__main__':
    import sys
    out=summarize()
    if sys.argv[1:]==['--write']:record(ROOT/'capacity.json',out)
    else:assert out==read(ROOT/'capacity.json')
    for k,v in out['by_origin'].items(): print(k,{a:round(x*100,3) for a,x in v.items()})
    print(out['contrast'])
