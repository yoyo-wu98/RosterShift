"""Independent, retrospective template check for the public tracking tasks and temporal integrity."""
import hashlib
import re
from collections import Counter
from lab.external import questions,story
from lab.holdout import groups
from lab.forks import ROOT,read,record
from lab.adapter import dataset
from society import parse
import sys

def template(q):
    """Trace the final holder backwards through the printed swaps, without model output or labels."""
    body,choices=q.split('Options:\n')
    first=body.split('First,')[0].split(': ',1)[1].split('.\n')[0].split('. \n')[0]
    names='Alice|Bob|Claire|Dave|Eve|Fred|Gertrude'
    person=re.search(r'At the end of the .*?, ('+names+r')\b',body)[1]
    exchanges=re.findall(r'('+names+r') and ('+names+r')\b',body.split('First,')[1])
    assert len(exchanges)==len(choices.splitlines())
    for left,right in reversed(exchanges):
        if person==left:person=right
        elif person==right:person=left
    name=re.search(r'\b'+person+r' (?:has a |gets |is playing |is dancing with )([^,]+)',first)[1].strip().rstrip('.')
    return next((line[1] for line in choices.splitlines() if line[4:]==name),None)
def inspect():
    reports={}
    for length in ('three','five','seven'):
        qs=list(questions() if length=='seven' else groups(length))
        official=read(ROOT/'records'/('raw-'+length+'.json'))['examples']
        seen={story(q) for q,_ in dataset(length)}
        after=read(ROOT/('holdout-'+length+'.json'))
        rows={v['i']:v for v in after}
        counts=Counter()
        for i,s,q,gold in qs:
            assert story(q) not in seen
            assert rows[i]['story']==s
            choices=dict(re.findall(r'^\(([A-Z])\) (.*)$',q,re.M))
            ref=official[i]['target_scores']
            assert {k.strip().rstrip('.') for k in ref}==set(choices.values())
            assert [k.strip().rstrip('.') for k in ref if ref[k]]==[choices[gold]]
            for method,pred in rows[i]['predictions'].items():
                assert int(pred==gold)==rows[i]['correct'][method]
            counts['template']+=int(template(q)==gold)
            counts['total']+=1
            folder='external' if length=='seven' else 'holdout-'+length
            for branch in ('plain','extract'):
                event=read(ROOT/'records'/folder/f'{i}-{branch}-0-0.json')
                assert event['request']['messages'][0]['content'].endswith(q)
                counts[branch+'_tokens']+=event['usage']['completion_tokens']
                counts[branch+'_in']+=event['usage']['prompt_tokens']
                counts[branch+'_cut']+=int(event['finish']=='length')
        reports[length]=dict(counts)
    return reports
if __name__=='__main__':
    out=inspect()
    if '--write' in sys.argv:record(ROOT/'audit.json',out)
    else:assert out==read(ROOT/'audit.json')
    print(out)
