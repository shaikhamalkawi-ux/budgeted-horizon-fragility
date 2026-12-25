"""Exact canonical witness allocation and partial-label common-shift certificates.
Integer months and integer-scaled MW. Outcomes (= A,D,?) are not used in ranking.
"""
from collections import defaultdict
import numpy as np
from . import inputs

def canonical_witness_area(cost,weight,groups,B):
    """Return envelope, chosen incidence at B, and counts across budgets 0..B-1.
    Groups ordered by first appearance. Within a group smallest shift wins ties;
    earlier groups are retained when current group gives no strict improvement.
    A common shift d crosses exactly records with c_i<=d and costs |G|d.
    Counts are exact allocations of the discrete area, not unique causal effects.
    """
    c,w=inputs(cost,weight,B)
    if len(groups)!=len(c):raise ValueError('one group per record')
    by=defaultdict(list)
    for i,g in enumerate(groups):by[g].append(i)
    choices=[];a=np.zeros(B+1,dtype=w.dtype)
    for ix in by.values():
        opts=sorted({int(c[i]) for i in ix})
        prev=a; a=prev.copy()
        dchoice=np.zeros(B+1,dtype=np.int32)
        for d in opts:
            b=len(ix)*d
            if b>B:break
            gain=sum(int(w[i]) for i in ix if c[i]<=d)
            val=prev[:-b]+gain
            mask=val>a[b:]
            a[b:][mask]=val[mask];dchoice[b:][mask]=d
        choices.append((ix,dchoice))
    budgets=np.arange(B+1,dtype=np.int64)
    at_B=np.zeros(len(c),dtype=bool)
    counts=np.zeros(len(c),dtype=np.int64)
    for ix,ch in reversed(choices):
        d=ch[budgets]
        for i in ix:
            at_B[i]=d[-1]>=c[i]
            counts[i]=np.count_nonzero(d[:-1]>=c[i])
        budgets-=len(ix)*d
    assert np.all(budgets>=0)
    assert sum(int(w[i]) for i in range(len(c)) if at_B[i])==int(a[-1])
    assert sum(int(w[i])*int(counts[i]) for i in range(len(c)))==sum(map(int,a[:-1]))
    return a,at_B,counts

def conditional_options(cost,weight,groups,labels):
    """Allowed group shifts and forced minimum, upper endpoints.
    A: observed commissioned (must not cross); D: observed late (must cross).
    Unknown: unconstrained. Outcome constraints are diagnostic, not factual
    assumptions for unknowns. With observed conflict no compatible group model.
    """
    if len(cost)!=len(weight) or len(groups)!=len(cost) or len(labels)!=len(cost) or not len(cost):raise ValueError('length mismatch')
    if any(x not in ('A','D','?') for x in labels):raise ValueError('invalid outcome')
    by=defaultdict(list)
    for i,g in enumerate(groups):by[g].append(i)
    options=[];conflicts=[];forcedcost=forcedloss=upper=0
    for g,ix in by.items():
        lo=max([0]+[int(cost[i]) for i in ix if labels[i]=='D'])
        hi=min([max(int(cost[i]) for i in ix)]+[int(cost[i])-1 for i in ix if labels[i]=='A'])
        if lo>hi:
            conflicts.append((g,len(ix),sum(int(weight[i]) for i in ix)));continue
        ds=sorted({lo,*(int(cost[i]) for i in ix if lo<int(cost[i])<=hi)})
        opts=[(len(ix)*d,sum(int(weight[i]) for i in ix if cost[i]<=d)) for d in ds]
        b,v=opts[0];forcedcost+=b;forcedloss+=v;upper+=opts[-1][1]
        options.append([(k-b,z-v) for k,z in opts])
    return options,conflicts,forcedcost,forcedloss,upper

def conditional_bounds(cost,weight,groups,labels,B=None):
    """Sharp feasible interval under specified model; B=None unrestricted."""
    opts,conflicts,b,v,u=conditional_options(cost,weight,groups,labels)
    if conflicts:return dict(feasible=False,conflicts=conflicts,min_budget=None,lower=None,upper=None)
    if B is None:return dict(feasible=True,conflicts=[],min_budget=b,lower=v,upper=u)
    if B<b:return dict(feasible=False,conflicts=[],min_budget=b,lower=None,upper=None)
    r=B-b
    # cap unused residual budget, because all group options are then affordable
    r=min(r,sum(max(k for k,z in o) for o in opts))
    a=np.zeros(r+1,dtype=np.int64)
    for o in opts:
        prev=a;a=prev.copy()
        for k,z in o[1:]:
            if k<=r:a[k:]=np.maximum(a[k:],prev[:-k]+z)
    return dict(feasible=True,conflicts=[],min_budget=b,lower=v,upper=v+int(a[-1]))
