# RosterShift · Which rights should an agent lose after a failure?

Three agents work in shifts, write public diaries and exchange messages during scheduled visits. An external adjudicator can temporarily revoke signing authority. A restricted worker can still draft a proposal. We ask who should receive limited corrective help, which fields a reviewer may amend and which lessons deserve a place in shared memory.

[Paper in Chinese](../论文.md) · [PDF](../RosterShift-4.0.pdf) · [Download the interactive reader](https://github.com/yoyo-wu98/RosterShift/releases/download/v4.0/results.html) · [Full replay archive](https://github.com/yoyo-wu98/RosterShift/releases/download/v4.0/RosterShift-4.0.zip)

## Who gets the one available amendment?

Across 32 paired worlds, each policy covers 576 scheduled worker-shifts. Realized compliant value averaged 53.67% when prior failures determined priority, 55.69% under an external lottery and 63.09% under priority for a current authorization or budget defect. The current-versus-history gain was 9.42 percentage points (paired 95% interval 6.42 to 12.57). Switching the allocation rule on fixed drafts accounted for 7.77 points on average across the two sets of drafts. The number of original unauthorized proposals rose from 160 to 164.

With current defects prioritized in both arms, adding custody yielded 0.19 points (−2.97 to +3.17). This comparison leaves the independent contribution of punishment uncertain.

In a retrospective replay, prepaying six credits raised average delivery but lowered delivery over the final three shifts by 5.41 points on the longer logs. Carrying unused credits forward raised late delivery by 3.01 points over expiring credits. Under a no-borrowing constraint with unit costs, expiring requests and flexible peak capacity, carryover maximizes the cumulative number of amendments at every prefix. [The allocator](../lab/credits.py) checks all 4,096 six-shift demand sequences against dynamic programming. This guarantee applies to counts. Agent responses to the new policy remain untested.

## Which field may a reviewer change?

In 80 seven-object stories excluded from the corresponding BBH development data, correcting only an inconsistent lookup direction solved 541/560 questions. Falling back to the model's own answer from the very same response solved 490/560. Complete stories rose from 45 to 76. The gain was 9.11 points (6.43 to 11.96) with no extra model call. Programs selected from three author conditions produced identical predictions.

A later label-mapping revision solved 222/222 and 390/390 questions on disjoint three- and five-object stories. The revised seven-object replay is retrospective. A hand-built parser written after seeing the results also solved all 1,172 questions. The tests concern a structured tracking family, with possible training exposure. These are local evaluations, with no official leaderboard submission or evidence of general software engineering gains.

## Reproduce

In the extracted RosterShift-4.0 directory run `python3 -B verify.py` to replay all 23,301 archived responses without network access. For inference use Python 3.10–3.13 with NumPy 2.1.3 and run `python3 -B verify.py --stats`. The Git checkout supports summary checks. See [study chronology](methods.md), [reproduction instructions](../REPRODUCE.zh-CN.md) and the [3.2 archive](https://github.com/yoyo-wu98/RosterShift/releases/tag/v3.2). Keep all benchmark material out of training data.
