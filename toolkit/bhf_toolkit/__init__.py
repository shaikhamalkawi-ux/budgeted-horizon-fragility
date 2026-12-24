"""Budgeted Horizon-Capacity Fragility: exact integer-scaled decimal input arithmetic."""
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import numpy as np
from math import gcd
from functools import reduce

def scaled_weights(values):
    ds=[Decimal(str(v)) for v in values]
    if not ds or any(not d.is_finite() or d<=0 for d in ds):
        raise ValueError("Capacities must be finite and strictly positive")
    places=max(0,max(-d.as_tuple().exponent for d in ds))
    # Construct exact integer from digits, avoiding Decimal context rounding.
    scale=10**places
    vals=[int(''.join(map(str,d.as_tuple().digits)))*10**(places+d.as_tuple().exponent) for d in ds]
    g=reduce(gcd,vals+[scale]); vals=[v//g for v in vals]; scale//=g
    total=sum(vals)
    return np.array(vals,dtype=np.int64 if total<=np.iinfo(np.int64).max else object),scale

def inputs(cost,weights,B):
    if not isinstance(B,(int,np.integer)) or B<0: raise ValueError("Budget must be a nonnegative integer")
    c=np.asarray(cost)
    if c.ndim!=1 or len(c)!=len(weights) or not len(c) or any(not isinstance(i,(int,np.integer)) or i<1 or i>np.iinfo(np.int64).max for i in c):
        raise ValueError("Positive integer costs and matching weights required")
    w=np.asarray(weights)
    if any(not isinstance(i,(int,np.integer)) or i<=0 for i in w): raise ValueError("Positive integer-scaled capacities required")
    C=sum(map(int,w))
    w=np.array(list(map(int,w)),dtype=np.int64 if C<=np.iinfo(np.int64).max else object)
    return c.astype(np.int64),w

def curve(cost,weights,B):
    c,w=inputs(cost,weights,B); a=np.zeros(B+1,dtype=w.dtype)
    for k,v in zip(c,w):
        if k<=B: a[k:]=np.maximum(a[k:],a[:-k]+v)
    return a

def audit(cost,weights,B):
    c,w=inputs(cost,weights,B); n=len(c)
    F=np.zeros((n+1,B+1),dtype=w.dtype); G=np.zeros_like(F)
    for j,k in enumerate(c):
        F[j+1]=F[j]
        if k<=B: F[j+1,k:]=np.maximum(F[j,k:],F[j,:-k]+w[j])
    for j in range(n-1,-1,-1):
        k=c[j]; G[j]=G[j+1]
        if k<=B: G[j,k:]=np.maximum(G[j+1,k:],G[j+1,:-k]+w[j])
    V=int(F[n,B]); E=[]; A=[]
    for j,k in enumerate(c):
        e=int(np.max(F[j]+G[j+1,::-1]))
        a=None if k>B else int(w[j])+int(np.max(F[j,:B-k+1]+G[j+1,B-k::-1]))
        assert max(e,-1 if a is None else a)==V
        E.append(e); A.append(a)
    return V,E,A

def classify(V,E,A,target):
    L=Fraction(target)
    if L<=0 or L>V: raise ValueError("Require 0 < loss target <= worst loss")
    return [a is not None and a>=L for a in A],[e<L for e in E]

def ihfi(a,C,n,beta):
    beta=Fraction(beta); T=beta*n
    if T<=0 or C<=0 or n<=0: raise ValueError("Positive beta, total and record count required")
    K=T.numerator//T.denominator
    if len(a)<=K: raise ValueError("Supply envelope through floor(beta*n)")
    return (sum(map(int,a[:K]))+(T-K)*int(a[K]))/(T*C)

def inverse_area(a,C,n,beta):
    """Independent inverse representation via positive jumps of the capacity envelope."""
    T=Fraction(beta)*n
    if T<=0 or C<=0: raise ValueError
    K=T.numerator//T.denominator
    val=Fraction(0)
    for b in range(1,K+1):
        val+=Fraction(int(a[b])-int(a[b-1]),C)*max(Fraction(0),1-Fraction(b,T))
    return val

def critical(a,C,q):
    L=Fraction(q)*C
    if not 0<L<=C: raise ValueError("Target fraction must be in (0,1]")
    return next((i for i,v in enumerate(a) if int(v)>=L),None)

def coupling_bounds(cost,weights,B):
    c=np.sort(cost); w=np.sort(weights)
    return curve(c,w,B),curve(c,w[::-1],B)

def concentration(weights):
    w=np.sort(np.asarray(weights,dtype=float)); S=w.sum(); n=len(w)
    return {'HHI':float(np.dot(w/S,w/S)),
            'Gini':float(np.dot(2*np.arange(1,n+1)-n-1,w)/(n*S)),
            'top10_share':float(w[-10:].sum()/S)}

def stratified_coupling_bounds(cost,weights,groups,B):
    """Sharp envelopes preserving capacity and cost multisets within each group."""
    c,w=inputs(cost,weights,B)
    if len(groups)!=len(c): raise ValueError("One group label per record required")
    slots={}
    for i,g in enumerate(groups):slots.setdefault(g,[]).append(i)
    lo=w.copy(); hi=w.copy()
    for ii in slots.values():
        ids=sorted(ii,key=lambda i:int(c[i])); vals=sorted(int(w[i]) for i in ii)
        lo[ids]=vals; hi[ids]=vals[::-1]
    return curve(c,lo,B),curve(c,hi,B)

def split_curve(cost,weights,k,B):
    """Exact uniform k-way split, weights scaled by k; budget in clone-years.
    Binary batches represent every number 0..k of clones of an original item."""
    if not isinstance(k,int) or k<1: raise ValueError("Positive integer split factor required")
    c,w=inputs(cost,weights,B); cc=[];ww=[]
    for ci,wi in zip(c,w):
        left=k; batch=1
        while left:
            m=min(batch,left);cc.append(int(ci)*m);ww.append(int(wi)*m)
            left-=m;batch*=2
    return curve(cc,ww,B)

def fractional_segments(cost,weights):
    """Exact breakpoints in original record-years and scaled capacities."""
    cs=list(map(int,cost));ws=list(map(int,weights))
    order=sorted(range(len(cs)),key=lambda i:Fraction(ws[i],cs[i]),reverse=True)
    b=0;v=0;out=[]
    for i in order:
        out.append((b,b+cs[i],v,ws[i])); b+=cs[i];v+=ws[i]
    return out

def fractional_integrated(cost,weights,beta):
    """Exact integral of the fractional relaxation, in the same normalization as IHFI."""
    T=Fraction(beta)*len(cost);C=sum(map(int,weights))
    if T<=0: raise ValueError("Positive range required")
    area=Fraction(0); end=0
    for a,b,v,w in fractional_segments(cost,weights):
        if a>=T:break
        d=min(T,b)-a
        area+=v*d+Fraction(w,2*(b-a))*d*d;end=b
    if T>end:area+=(T-end)*C
    return area/(T*C)
