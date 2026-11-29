"""HYP-002 preregistered discovery inference. No archive access."""
import math
import random
from collections import defaultdict
from .execution import check

CANDIDATES=("reversal","continuation")
LENGTHS=(5,2,10,20)
REPLICATES=20000
SEED=4317
HURDLE=2.50


def centered_blocks(values,length):
    """Circular sums of centered observations for all possible starts."""
    n=len(values)
    check(n>0 and 1<=length<=n,"Invalid block length")
    mean=math.fsum(values)/n
    centered=[x-mean for x in values]
    doubled=centered+centered
    return mean,[math.fsum(doubled[i:i+length]) for i in range(n)]


def paired_bootstrap(differences,length,*,replicates=REPLICATES):
    """Shared row-index draws for both candidates; deterministic seed per length.

    Circular moving-block resampling; last block truncated to n. Sum of
    centered sampled blocks divided by n equals the centered resampled mean.
    """
    check(set(differences)==set(CANDIDATES),"Expected exactly two directional arms")
    n=len(differences[CANDIDATES[0]])
    check(type(replicates) is int and replicates>0 and 1<=length<=n,"Invalid bootstrap size")
    check(all(len(v)==n and all(math.isfinite(x) for x in v)
              for v in differences.values()),"Invalid paired observations")
    means={}
    blocks={}
    tails={}
    full,tail=divmod(n,length)
    for a in CANDIDATES:
        means[a],blocks[a]=centered_blocks(differences[a],length)
        if tail:
            _,tails[a]=centered_blocks(differences[a],tail)
    rng=random.Random(SEED)
    draws={a:[] for a in CANDIDATES}
    for _ in range(replicates):
        starts=[rng.randrange(n) for _ in range(full)]
        extra=rng.randrange(n) if tail else None
        for a in CANDIDATES:
            total=math.fsum(blocks[a][i] for i in starts)
            if extra is not None:
                total+=tails[a][extra]
            draws[a].append(total/n)
    results={}
    rank=(975*replicates+999)//1000-1
    for a in CANDIDATES:
        mu=means[a]
        samples=draws[a]
        p=(1+sum(x>=mu-HURDLE for x in samples))/(replicates+1)
        lower=mu-sorted(samples)[rank]
        results[a]={"mean_uplift_usd":mu,"p_one_sided":p,
                    "lower_simultaneous_97_5_usd":lower}
    return results


def holm(pvalues):
    check(set(pvalues)==set(CANDIDATES),"Holm family must contain both candidates")
    check(all(math.isfinite(p) and 0<=p<=1 for p in pvalues.values()),"Invalid p-value")
    order=sorted(pvalues,key=lambda a:(pvalues[a],a))
    adjusted={}
    running=0.
    for i,a in enumerate(order):
        running=max(running,min(1.,(len(order)-i)*pvalues[a]))
        adjusted[a]=running
    return {a:{"p_adjusted":adjusted[a],"reject":adjusted[a]<=.05} for a in CANDIDATES}


def removal_checks(dates,values):
    """Remove largest paired daily/yearly USD contribution; ties earliest."""
    check(len(dates)==len(values) and len(values)>1,"Invalid removal sample")
    check(all(a<b for a,b in zip(dates,dates[1:])),"Dates not strictly increasing")
    check(all(math.isfinite(v) for v in values),"Invalid daily difference")
    best=max(range(len(values)),key=lambda i:values[i])
    by_year=defaultdict(list)
    for day,v in zip(dates,values):
        by_year[day[:4]].append(v)
    check(len(by_year)>1,"Need multiple years")
    best_year=max(sorted(by_year),key=lambda y:math.fsum(by_year[y]))
    other=[v for d,v in zip(dates,values) if d[:4]!=best_year]
    without_day=math.fsum(v for i,v in enumerate(values) if i!=best)/(len(values)-1)
    without_year=math.fsum(other)/len(other)
    return {"best_paired_day":dates[best],"best_paired_year":best_year,
            "mean_without_best_day":without_day,"mean_without_best_year":without_year}


def infer(dates,differences):
    """Run complete frozen family at all block lengths; no early stopping."""
    check(len(dates)>=1000,"Insufficient weekday rows")
    check(all(a<b for a,b in zip(dates,dates[1:])),"Dates not strictly increasing")
    check(all(len(v)==len(dates) for v in differences.values()),"Daily denominator mismatch")
    results={str(length):paired_bootstrap(differences,length) for length in LENGTHS}
    primary=results["5"]
    adjusted=holm({a:primary[a]["p_one_sided"] for a in CANDIDATES})
    for a in CANDIDATES:
        primary[a].update(adjusted[a])
        primary[a].update(removal_checks(dates,differences[a]))
        primary[a]["paired_screen_pass"]=(primary[a]["reject"] and
            primary[a]["lower_simultaneous_97_5_usd"]>HURDLE and
            primary[a]["mean_without_best_day"]>0 and primary[a]["mean_without_best_year"]>0)
    return {"replicates":REPLICATES,"seed":SEED,"hurdle_usd":HURDLE,
            "block_results":results}
