"""Exact within-period precision certificates for uncapped budgeted horizon fragility.

Coarse annual endpoint H and year y give cost g*(H-y+1); fine slots are
1..g (month for g=12). Unknown slots independently vary over 1..g.
All scenario certificates use a fixed absolute loss target, not a changing
fraction of each completion's own optimum.
"""
from fractions import Fraction
import numpy as np
from . import curve,audit,ihfi,stratified_coupling_bounds

def costs(years,H,slots,g=12):
    if not isinstance(g,int) or g<1 or not isinstance(H,int):raise ValueError("Integer horizon and positive number of slots required")
    if len(years)!=len(slots) or not len(years):raise ValueError("Matching nonempty inputs required")
    if any(not isinstance(y,(int,np.integer)) or y>H for y in years):raise ValueError("Incumbent integer years required")
    if any(s is not None and (not isinstance(s,(int,np.integer)) or not 1<=s<=g) for s in slots):raise ValueError("Fine slots must lie in 1..g; None is unknown")
    coarse=np.asarray([g*(H-int(y)+1) for y in years],dtype=np.int64)
    lo=np.asarray([int(c)-(g-1 if s is None else int(s)-1) for c,s in zip(coarse,slots)])
    hi=np.asarray([int(c)-(0 if s is None else int(s)-1) for c,s in zip(coarse,slots)])
    return lo,hi

def envelope(years,H,slots,w,B,g=12):
    c_lo,c_hi=costs(years,H,slots,g)
    return curve(c_hi,w,B),curve(c_lo,w,B)

def flags(years,H,slots,w,B,L,g=12):
    """Exact all/some completion classification; require severe attainable for every completion."""
    c_lo,c_hi=costs(years,H,slots,g)
    vlo,elo,alo=audit(c_hi,w,B);vhi,ehi,ahi=audit(c_lo,w,B)
    L=Fraction(L)
    if not 0<L<=vlo:raise ValueError("Positive target must be attainable even at maximal costs")
    p_all=[a is not None and a>=L for a in alo]
    p_some=[a is not None and a>=L for a in ahi]
    n_all=[e<L for e in ehi]
    n_some=[e<L for e in elo]
    assert all(not a or b for a,b in zip(p_all,p_some))
    assert all(not a or b for a,b in zip(n_all,n_some))
    return {'V_lower':vlo,'V_upper':vhi,'possible_all':p_all,'possible_some':p_some,'necessary_all':n_all,'necessary_some':n_some}

def normalized_integral(a,w,beta,g=12):
    return ihfi(a,sum(map(int,w)),len(w),Fraction(beta)*g)
