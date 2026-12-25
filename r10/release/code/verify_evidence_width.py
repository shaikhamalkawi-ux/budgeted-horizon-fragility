"""R10 planning prototype: exact difference interval and a separate audit budget.
Synthetic small cases only, not a rerun of R09 or validation on real outcomes.
Python standard library, deterministic seed.
"""
from itertools import product, combinations
from random import Random
import json

def sharp_bounds(coeffs, labels):
    known = sum(c*y for c,y in zip(coeffs,labels) if y is not None)
    unknown = [c for c,y in zip(coeffs,labels) if y is None]
    return known + sum(min(c,0) for c in unknown), known + sum(max(c,0) for c in unknown)

def enumerate_bounds(coeffs, labels):
    unknown = [i for i,y in enumerate(labels) if y is None]
    vals = []
    for z in product((0,1),repeat=len(unknown)):
        resolved = list(labels)
        for i,y in zip(unknown,z):
            resolved[i] = y
        vals.append(sum(c*y for c,y in zip(coeffs,resolved)))
    return min(vals), max(vals)

def audit_width_reduction(coeffs, labels, audit_set):
    return sum(abs(coeffs[i]) for i in audit_set if labels[i] is None)

def main():
    rng = Random(13120261225)
    trials = 300
    checks = {"analytic_vs_enumerated":0,"audit_analytic_vs_enumerated":0,
              "interval_nesting":0,"width_reduction_exact":0,"optimal_equal_cost_audit":0}
    for case in range(trials):
        n = rng.randint(1,9)
        weights = [rng.randrange(0,101) for _ in range(n)]
        k = rng.randrange(n+1)
        a = set(rng.sample(range(n),k))
        b = set(rng.sample(range(n),k))
        coeff = [w*((i in a)-(i in b)) for i,w in enumerate(weights)]
        truth = [rng.randrange(2) for _ in range(n)]
        labels = [truth[i] if rng.random()<0.44 else None for i in range(n)]
        unknown = [i for i,x in enumerate(labels) if x is None]
        q = rng.randrange(len(unknown)+1)
        audit = sorted(unknown,key=lambda i:(-abs(coeff[i]),i))[:q]
        lo,hi = sharp_bounds(coeff,labels)
        assert (lo,hi) == enumerate_bounds(coeff,labels)
        checks["analytic_vs_enumerated"]+=1
        reviewed = [truth[i] if i in audit else labels[i] for i in range(n)]
        lo2,hi2 = sharp_bounds(coeff,reviewed)
        assert (lo2,hi2)==enumerate_bounds(coeff,reviewed)
        checks["audit_analytic_vs_enumerated"]+=1
        assert lo<=lo2<=hi2<=hi
        checks["interval_nesting"]+=1
        assert (hi-lo)-(hi2-lo2)==audit_width_reduction(coeff,labels,audit)
        checks["width_reduction_exact"]+=1
        brute = max(audit_width_reduction(coeff,labels,S) for S in combinations(unknown,q))
        assert audit_width_reduction(coeff,labels,audit)==brute
        checks["optimal_equal_cost_audit"]+=1
    return {"purpose":"mathematical prototype only; synthetic exhaustive checks, no real-data experiment",
            "seed":13120261225,"instances":trials,"passed":sum(checks.values()),"checks":checks,
            "assumptions":"fixed policy sets, nonnegative capacity, independent binary unknown labels; audit reveals a correct label, equal audit cost"}

if __name__=='__main__':
    print(json.dumps(main(),indent=2))
