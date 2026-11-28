"""Paired sign tests on fixed calendar blocks, with Holm familywise adjustment."""
from itertools import combinations
from math import comb
from statistics import mean, median


def holm(pvalues):
    ordered = sorted(pvalues, key=pvalues.get)
    adjusted = {}
    highest = 0.0
    for i, key in enumerate(ordered):
        highest = max(highest, min(1.0, (len(ordered)-i)*pvalues[key]))
        adjusted[key] = highest
    return adjusted


def sign_test(values):
    nonzero = [x for x in values if x]
    n = len(nonzero)
    positive = sum(x>0 for x in nonzero)
    k = min(positive,n-positive)
    p = min(1., 2*sum(comb(n,i) for i in range(k+1))/2**n)
    return {"nonzero_blocks":n, "positive_blocks":positive, "p":p}


def paired_costs(screen, days, universe):
    panel = {(r["day"],r["instrument"]):r["base_fraction"] for r in screen["hours"] if r["eligible"]}
    common = set(screen["common_dates"])
    rows = {}
    for a,b in combinations(universe,2):
        difference = {d:panel[d,a]-panel[d,b] for d in common}
        def blocked(groups):
            return [mean(difference[d] for d in g) for g in groups if all(d in common for d in g)]
        blocks = blocked([days[i:i+2] for i in range(0,len(days)-1,2)])
        years = blocked([[d for d in days if d.startswith(year)] for year in sorted({d[:4] for d in days})])
        rows[a+" minus "+b] = {
            "paired_dates":len(common), "median_paired_difference":median(difference.values()) if difference else None,
            "complete_blocks":len(blocks),"primary":sign_test(blocks),"year_sensitivity":sign_test(years)}
    for test in ("primary","year_sensitivity"):
        adjusted = holm({k:r[test]["p"] for k,r in rows.items()})
        for k,row in rows.items():
            row[test]["p_holm"] = adjusted[k]
    return rows
