"""Record-level severe-scenario audit. Derived data input as in run.py.
Outputs only aggregate diagnostics; no source project identities."""
import argparse,itertools,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp,Bounds,LinearConstraint
from run import extract,instance
OUT=Path(__file__).resolve().parent/'results'

def audit(c,w,B):
    n=len(c); F=np.zeros((n+1,B+1)); G=np.zeros_like(F)
    for j in range(n):
        k=c[j]; F[j+1]=F[j]
        if k<=B: F[j+1,k:]=np.maximum(F[j,k:],F[j,:-k]+w[j])
    for j in range(n-1,-1,-1):
        k=c[j]; G[j]=G[j+1]
        if k<=B: G[j,k:]=np.maximum(G[j+1,k:],G[j+1,:-k]+w[j])
    E=np.empty(n); I=np.full(n,-np.inf)
    for j,k in enumerate(c):
        E[j]=np.max(F[j]+G[j+1,::-1])
        if k<=B:
            b=B-k
            I[j]=w[j]+np.max(F[j,:b+1]+G[j+1,b::-1])
    V=F[n,B]
    assert np.allclose(np.maximum(E,I),V,rtol=1e-10,atol=1e-8)
    return V,E,I

def classification(V,E,I,L,tol):
    assert L<=V+tol
    return I>=L-tol,E<L-tol

def main(data):
    rng=np.random.default_rng(4620359); counts=dict(instances=0,budgets=0,item_condition_checks=0,classification_checks=0,milp_conditional_checks=0)
    # Exhaustive verification of both conditional optima and target membership;
    # integer weights ensure exact comparison; all budgets including zero.
    for k in range(100):
        n=int(rng.integers(1,9)); c=rng.integers(1,7,n); w=rng.integers(1,15,n).astype(float)
        Z=np.array(list(itertools.product([0,1],repeat=n)),dtype=bool)
        cost=Z@c; val=Z@w
        for B in range(int(c.sum())+1):
            V,E,I=audit(c,w,B); f=cost<=B
            assert V==max(val[f])
            for j in range(n):
                assert E[j]==max(val[f&~Z[:,j]])
                assert I[j]==max(val[f&Z[:,j]],default=-np.inf)
                counts['item_condition_checks']+=2
            for eta in [.5,.95,.99,1.0]:
                target=eta*V; sel=Z[f&(val>=target)]
                p,m=classification(V,E,I,target,0)
                assert np.array_equal(p,sel.any(axis=0))
                assert np.array_equal(m,sel.all(axis=0))
                counts['classification_checks']+=2*n
            counts['budgets']+=1
        counts['instances']+=1
    ds=extract(data); H0={'CCUS capture':2030,'CCUS storage':2030,'Hydrogen':2027,'Grid queue':2030}
    rows=[]
    for name,d in ds.items():
        for H in range(H0[name]-2,H0[name]+3):
            _,_,c,w,a,*_=instance(d,H); n=len(c); S=w.sum(); B=int(.1*n)
            V,E,I=audit(c,w,B); tol=1e-10*S; assert abs(V-a[B])<=tol
            delta=np.maximum(V-E,0); rank=int(np.argmax(delta))
            row={'view':name,'horizon':H,'n':n,'B':B,'V_pct':100*V/S,
                 'best_exclusion_pp':100*delta[rank]/S,
                 'largest_capacity_exclusion_pp':100*delta[np.argmax(w)]/S,
                 'largest_ratio_exclusion_pp':100*delta[np.argmax(w/c)]/S,
                 'feasible_items':int((c<=B).sum())}
            for eta in [.9,.95,.99,1.0]:
                p,m=classification(V,E,I,eta*V,tol)
                row[f'possible_{eta}']=int(p.sum()); row[f'necessary_{eta}']=int(m.sum())
            if H==H0[name]:
                # Independent conditioned MILP for three distinct audit choices,
                # both forced in (when feasible) and forced out.
                for j in sorted({rank,int(np.argmax(w)),int(np.argmax(w/c)),int(np.argmin(c))}):
                    for z in [0,1]:
                        if z==1 and c[j]>B: continue
                        lb=np.zeros(n); ub=np.ones(n); lb[j]=ub[j]=z
                        r=milp(-w,integrality=np.ones(n),bounds=Bounds(lb,ub),constraints=LinearConstraint(c,0,B),options={'mip_rel_gap':1e-10,'time_limit':30})
                        assert r.success and np.isclose(-r.fun, I[j] if z else E[j],rtol=1e-8,atol=1e-6)
                        counts['milp_conditional_checks']+=1
            rows.append(row)
    df=pd.DataFrame(rows); df.to_csv(OUT/'witness_audit.csv',index=False)
    (OUT/'witness_verification.json').write_text(json.dumps(counts,indent=2)+'\n')
    print(df[df.apply(lambda x:x['horizon']==H0[x['view']],axis=1)].to_string(index=False))
    print(json.dumps(counts,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--data',required=True,type=Path); main(p.parse_args().data)
