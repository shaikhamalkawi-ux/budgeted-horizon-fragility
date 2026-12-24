"""Exact stratification and record-resolution sensitivity, using frozen R03 inputs."""
from pathlib import Path
import sys,itertools,argparse,json
from fractions import Fraction as F
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).parent/'toolkit'))
from bhf_toolkit import *
from experiment_r03 import SRC,H0,brute
from run import extract,instance
OUT=Path(__file__).parent/'results'
GROUPS={'CCUS capture':('Project_type_2025','Status'),'CCUS storage':('Project_type_2025','Status'),
        'Hydrogen':('technology_2021','country_2021'),'Grid queue':('type_2024','state_2024')}
def permutations_in_groups(w,g):
    groups={}
    for i,v in enumerate(g):groups.setdefault(v,[]).append(i)
    for p in itertools.product(*(set(itertools.permutations(w[i] for i in ids)) for ids in groups.values())):
        z=list(w)
        for ids,v in zip(groups.values(),p):
            for i,a in zip(ids,v):z[i]=a
        yield z

def verify():
    rng=np.random.default_rng(4620404);checks={'synthetic_instances':0,'stratified_permutations':0,'pointwise_extreme_checks':0,'split_bruteforce_checks':0,'split_integral_checks':0,'split_pointwise_checks':0}
    for i in range(40):
        n=int(rng.integers(2,6));c=list(map(int,rng.integers(1,5,n)));w=list(map(int,rng.integers(1,20,n)));g=list(map(int,rng.integers(0,2,n)));K=sum(c);C=sum(w); beta=F(2,3)
        lo,hi=stratified_coupling_bounds(c,w,g,K); allp=list(permutations_in_groups(w,g));a=[brute(c,p,K) for p in allp];assert list(lo)==list(map(min,zip(*a))) and list(hi)==list(map(max,zip(*a)))
        checks['stratified_permutations']+=len(a);checks['pointwise_extreme_checks']+=2*(K+1)
        old=curve(c,w,K)
        for k in [1,2,4,8]:
            s=split_curve(c,w,k,K*k)
            if k<=2:
                b=brute([x for x in c for _ in range(k)],[x for x in w for _ in range(k)],K*k)
                assert list(s)==b;checks['split_bruteforce_checks']+=len(b)
            seg=fractional_segments(c,w);j=0
            for B,v in enumerate(s):
                t=F(B,k)
                while j<len(seg)-1 and t>seg[j][1]:j+=1
                a,b,v0,wi=seg[j];U=v0+F(wi,b-a)*(t-a)
                assert F(v,k)<=U and U-F(v,k)<=F(max(w),k)
                assert F(v,k)>=old[B//k]
                checks['split_pointwise_checks']+=1
            z=ihfi(s,C*k,n*k,beta);u=fractional_integrated(c,w,beta)
            assert 0<=u-z<=F(max(w),C*k)
            if k>1:assert z>=prev
            prev=z;checks['split_integral_checks']+=1
        checks['synthetic_instances']+=1
    return checks

def main(data):
    checks=verify();ds=extract(data); rows=[];split=[];points=0
    for view,d in ds.items():
        fn,col=SRC[view];raw=pd.read_csv(next(data.rglob(fn)),dtype=str).fillna('<missing>')
        for H in range(H0[view]-2,H0[view]+3):
            _,x,c,_,_,*_=instance(d,H);w,scale=scaled_weights(raw.loc[x.index,col]);C=sum(map(int,w));n=len(w);K=n//2;g1,g2=GROUPS[view]
            groups1=raw.loc[x.index,g1].tolist();groups2=list(zip(groups1,raw.loc[x.index,g2].tolist()))
            v=curve(c,w,K);l0,u0=coupling_bounds(c,w,K);l1,u1=stratified_coupling_bounds(c,w,groups1,K);l2,u2=stratified_coupling_bounds(c,w,groups2,K)
            assert np.all(l0<=l1) and np.all(l1<=l2) and np.all(l2<=v) and np.all(v<=u2) and np.all(u2<=u1) and np.all(u1<=u0);points+=6*(K+1)
            for beta in [F(1,20),F(1,10),F(1,5),F(1,2)]:
                vv=[ihfi(a,C,n,beta) for a in [l0,l1,l2,v,u2,u1,u0]]
                rows.append(dict(view=view,H=H,n=n,beta=float(beta),group1=g1,group2=g2,groups1=len(set(groups1)),groups2=len(set(groups2)),**{k:float(z) for k,z in zip(['global_min','type_min','refined_min','actual','refined_max','type_max','global_max'],vv)},width_reduction= float(1-(vv[4]-vv[2])/(vv[6]-vv[0])) if vv[6]>vv[0] else None))
            # All horizons, four split factors. At beta=.10 and .20, original fractional solution is the same normalization.
            for k in [1,2,5,10]:
                a=split_curve(c,w,k,k*n//5)
                for beta in [F(1,10),F(1,5)]:
                    z=ihfi(a,k*C,k*n,beta);u=fractional_integrated(c,w,beta);bound=F(max(map(int,w)),k*C)
                    assert 0<=u-z<=bound
                    split.append(dict(view=view,H=H,n=n,k=k,beta=float(beta),IHFI=float(z),fractional_IHFI=float(u),gap=float(u-z),certificate=float(bound)))
    a=pd.DataFrame(rows); b=pd.DataFrame(split)
    a.to_csv(OUT/'R04_stratified_coupling.csv',index=False);b.to_csv(OUT/'R04_resolution.csv',index=False)
    for _,g in b.groupby(['view','H','beta']):
        vals=g.set_index('k').IHFI
        assert vals[1]<=vals[2] and vals[1]<=vals[5] and vals[2]<=vals[10] and vals[5]<=vals[10]
    checks.update({'empirical_horizon_cases':20,'empirical_pointwise_nesting_checks':points,'empirical_strata_range_checks':len(a),'empirical_resolution_checks':len(b)})
    (OUT/'R04_verification.json').write_text(json.dumps(checks,indent=2)+'\n')
    print(a[(a.beta==.1)&(a.apply(lambda r:r.H==H0[r['view']],axis=1))].to_string(index=False));print(b[(b.beta==.1)&(b.apply(lambda r:r.H==H0[r['view']],axis=1))].to_string(index=False));print(checks)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True,type=Path);main(p.parse_args().data)
