"""Clustered inference for the final two independent task lengths."""
from lab.forks import ROOT, read
from analysis import holm, paired
import numpy as np

def replication():
    groups={};tests={}
    for name,n in [('three',3),('five',5),('seven',7)]:
        rows=read(ROOT/('holdout-'+name+'.json'))
        ids=sorted({row['story'] for row in rows})
        assert len(ids)*n==len(rows)
        stats={};rates={}
        for method in rows[0]['correct']:
            scores=np.array([sum(row['correct'][method] for row in rows if row['story']==i) for i in ids])
            stats[method]=dict(total=int(scores.sum()),complete=int((scores==n).sum()))
            rates[method]=scores/n
        if name!='seven':
            for method in ['exact','plain','fallback','engineer']:
                tests[name+'-'+method]=paired(rates['custody']-rates[method])
        groups[name]=dict(questions=len(rows),stories=len(ids),scores=stats,
                          shortened=sum(row['alias'] for row in rows),direction=sum(row['changed'] for row in rows),
                          identical=all(len({row['predictions'][a] for a in ('engineer','clinic','custody')})==1 for row in rows))
    holm(tests)
    return dict(groups=groups,tests=tests)
