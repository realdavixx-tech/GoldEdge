"""Single directional candidate inference; no archive access."""
import math
import random
from .execution import check
from .hyp002_stats import centered_blocks,removal_checks,LENGTHS,REPLICATES,SEED,HURDLE


def bootstrap(values,length,replicates=REPLICATES):
    n=len(values)
    check(type(replicates) is int and replicates>0 and 1<=length<=n,
          "Invalid bootstrap size")
    check(all(math.isfinite(v) for v in values),"Invalid paired observations")
    mean,blocks=centered_blocks(values,length)
    full,tail=divmod(n,length)
    tails=centered_blocks(values,tail)[1] if tail else None
    rng=random.Random(SEED)
    draws=[]
    for _ in range(replicates):
        total=math.fsum(blocks[rng.randrange(n)] for _ in range(full))
        if tail:
            total+=tails[rng.randrange(n)]
        draws.append(total/n)
    rank=(95*replicates+99)//100-1
    return {"mean_uplift_usd":mean,
            "p_one_sided":(1+sum(x>=mean-HURDLE for x in draws))/(replicates+1),
            "lower_95_usd":mean-sorted(draws)[rank]}


def infer(dates,values):
    check(len(dates)==len(values)==1827,"Invalid discovery weekday denominator")
    result={str(k):bootstrap(values,k) for k in LENGTHS}
    p=result["5"]
    p.update(removal_checks(dates,values))
    p["paired_screen_pass"]=(p["p_one_sided"]<=.05 and p["lower_95_usd"]>HURDLE
        and p["mean_without_best_day"]>0 and p["mean_without_best_year"]>0)
    return {"replicates":REPLICATES,"seed":SEED,"hurdle_usd":HURDLE,"blocks":result}
