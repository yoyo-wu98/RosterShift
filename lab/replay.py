"""Reconstruct all model requests and decisions using only the standard library."""
from lab.forks import run
from lab import adapter, charter, commons, court, dockets, external, jurisdiction, holdout

def replay():
    if not __debug__:raise RuntimeError("Please enable assertions")
    run()
    dockets.simulate()
    for stage in ('admission','public','transfer'):commons.run(stage)
    for stage in ('rules','five','seven','reverse'):charter.run(stage)
    for stage in ('three','five','seven','fleet','reverse'):
        adapter.validate(stage)
        jurisdiction.evaluate(stage)
    jurisdiction.evaluate('hotline')
    external.evaluate()
    court.trial()
    for name in ("three","five","seven"):holdout.trial(name)
