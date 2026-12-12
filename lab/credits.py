"""Protect one amendment per shift. Only carry unused capacity forward."""
from dataclasses import dataclass, field
from itertools import product

@dataclass
class Credits:
    """Use once per shift, including empty shifts. Give each team a separate instance."""
    shifts: int = 6
    _spent: int = field(default=0, init=False)
    _closed: int = field(default=0, init=False)

    def __post_init__(self):
        if type(self.shifts) is not int or self.shifts < 1:
            raise ValueError('shifts must be a positive integer')

    @property
    def balance(self):
        return self._closed - self._spent

    def award(self, shift, eligible):
        """Input is a sequence of distinct, pre-ranked case IDs. Shift starts at 1."""
        if type(shift) is not int or shift != self._closed+1 or shift > self.shifts:
            raise ValueError('missing, repeated or out-of-range shift')
        ranked=tuple(eligible)
        if len(set(ranked))!=len(ranked):
            raise ValueError('duplicate case')
        chosen=ranked[:self.balance+1]
        self._spent+=len(chosen)
        self._closed=shift
        return chosen

def exhaustive():
    """Offline upper bound by independent dynamic programming on every demand sequence."""
    from functools import lru_cache
    @lru_cache(None)
    def bound(remaining,bank):
        if not remaining:return 0
        return max(n+bound(remaining[1:],bank+1-n)
                   for n in range(int(remaining[0]>0),min(bank+1,remaining[0])+1))
    better=0
    for requests in product(range(4),repeat=6):
        policy=Credits()
        total=0
        for t,n in enumerate(requests,1):
            ids=policy.award(t,range(n))
            assert set(range(min(1,n)))<=set(ids)<=set(range(n))
            total+=len(ids)
            assert total<=t and policy.balance==t-total
        assert total==bound(requests,0)
        better+=int(total>sum(n>0 for n in requests))
    policy=Credits(1)
    for bad in [(0,[]),(2,[]),(1,[2,2])]:
        try:policy.award(*bad)
        except ValueError:pass
        else:raise AssertionError('invalid request accepted')
    assert policy.award(1,['a'])==('a',)
    for t in (1,2):
        try:policy.award(t,[])
        except ValueError:pass
        else:raise AssertionError('invalid shift accepted')
    return dict(sequences=4**6,strictly_more=better)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    print(exhaustive())
