"""A conservative projection for shortened names. All options must share one suffix."""
import re
from lab.adapter import project

def certified_label(value,question,facts):
    direct=project(value,question)
    if direct is not None or facts is None or type(value)!=str:
        return direct
    options=re.findall(r'^\(([A-Z])\) (.+)$',question,flags=re.M)
    domain=set(facts['initial'] if facts['reverse'] else facts['initial'].values())
    if len(options)!=len(domain) or value not in domain:
        return None
    # Require one identical trailing phrase for every option; no task-specific keywords or partial matches.
    names=[text.split() for _,text in options]
    candidates=[]
    for n in range(1,min(map(len,names))):
        if len({tuple(words[-n:]) for words in names})!=1:
            continue
        mapping={' '.join(words[:-n]):key for (key,_),words in zip(options,names)}
        if set(mapping)==domain:
            candidates.append(mapping[value])
    return candidates[0] if len(candidates)==1 else None
