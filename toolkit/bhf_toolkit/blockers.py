"""Set-level exclusion certificates for conditional BHF scenarios, exact integer weights.
A blocker prevents a specified severe loss only by imposing no-crossing constraints.
This is not causal or a guarantee of implementation feasibility.
"""
from fractions import Fraction
from . import inputs, curve, audit
import numpy as np

def optimize_witness(c,w,B,excluded=()):
    """Optimal feasible coalition, exact DP and deterministic backtrack."""
    c,w=inputs(c,w,B); n=len(c); blocked=set(excluded)
    if any(i<0 or i>=n for i in blocked):raise ValueError("Invalid excluded record index")
    idx=[i for i in range(n) if i not in blocked and c[i]<=B]
    F=np.zeros((len(idx)+1,B+1),dtype=w.dtype)
    for j,i in enumerate(idx):
        k=int(c[i]);F[j+1]=F[j]
        F[j+1,k:]=np.maximum(F[j,k:],F[j,:-k]+w[i])
    b=B;S=[]
    for j in range(len(idx)-1,-1,-1):
        i=idx[j]; k=int(c[i])
        if F[j+1,b]>F[j,b]:
            assert b>=k and F[j+1,b]==F[j,b-k]+w[i]
            S.append(i);b-=k
    V=int(F[-1,B]);assert sum(int(w[i]) for i in S)==V and sum(int(c[i]) for i in S)<=B
    return V,tuple(sorted(S))

def residual(c,w,B,excluded=()):
    blocked=set(excluded); keep=[i for i in range(len(c)) if i not in blocked]
    return int(curve([c[i] for i in keep],[int(w[i]) for i in keep],B)[-1]) if keep else 0

def disjoint_witnesses(c,w,B,L):
    """Every disjoint severe witness needs a distinct excluded record."""
    L=Fraction(L); V,_=optimize_witness(c,w,B)
    if not 0<L<=V:raise ValueError("Require attainable positive severe target")
    blocked=set();witnesses=[]
    while True:
        val,S=optimize_witness(c,w,B,blocked)
        if val<L:return witnesses
        assert S and not blocked.intersection(S)
        witnesses.append(S);blocked.update(S)

def policies(c,w,B,kmax=10):
    """Compare predeclared static and adaptive review priorities, deterministic ties."""
    c,w=inputs(c,w,B)
    n=len(c); kmax=min(kmax,n)
    V,E,_=audit(c,w,B)
    rank_ratio=lambda i:Fraction(int(w[i]),int(c[i]))
    orders={
      'capacity': sorted(range(n),key=lambda i:(-int(w[i]),-rank_ratio(i),i)),
      'ratio': sorted(range(n),key=lambda i:(-rank_ratio(i),-int(w[i]),i)),
      'static_REL': sorted(range(n),key=lambda i:(-(V-E[i]),-rank_ratio(i),i))
    }
    out={name:(tuple(order[:kmax]),[residual(c,w,B,order[:k]) for k in range(1,kmax+1)]) for name,order in orders.items()}
    chosen=[]; values=[]; left=list(range(n))
    for _ in range(kmax):
        v,e,_=audit(c[left],w[left],B)
        j=min(range(len(left)),key=lambda j:(-(v-e[j]),-rank_ratio(left[j]),left[j]))
        chosen.append(left.pop(j));values.append(e[j])
    out['adaptive_REL']=(tuple(chosen),values)
    for order,vs in out.values():
        assert all(x>=y for x,y in zip([V]+vs,vs))
    return V,out
