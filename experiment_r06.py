"""Independent severe-coalition review-set checks and real-input experiments."""
from pathlib import Path
import sys,argparse,itertools,json,time
from fractions import Fraction as F
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).parent/'toolkit'))
from bhf_toolkit import scaled_weights,audit
from bhf_toolkit.blockers import optimize_witness,residual,disjoint_witnesses,policies
from experiment_r03 import SRC,H0
from run import extract,instance
OUT=Path(__file__).parent/'results'

def verify():
    rng=np.random.default_rng(4620606);checks={'instances':0,'set_residual_comparisons':0,'hitting_equivalence_checks':0,'minimum_cardinality_brackets':0,'policy_path_checks':0,'witness_checks':0}
    for _ in range(45):
        n=int(rng.integers(2,8)); c=list(map(int,rng.integers(1,7,n)));w=list(map(int,rng.integers(1,30,n)));B=int(rng.integers(1,sum(c)+1))
        allsets=[frozenset(i for i in range(n) if mask>>i&1) for mask in range(1<<n)]
        feasible=[(S,sum(w[i] for i in S)) for S in allsets if sum(c[i] for i in S)<=B]
        V=max(v for _,v in feasible)
        if not V:continue
        L=F(4,5)*V;severe=[S for S,v in feasible if v>=L]; true=[]
        for T in allsets:
            v=max(v for S,v in feasible if S.isdisjoint(T));a,S=optimize_witness(c,w,B,T)
            assert a==v==residual(c,w,B,T);assert frozenset(S).isdisjoint(T)
            assert (v<L)==all(not T.isdisjoint(S) for S in severe)
            checks['set_residual_comparisons']+=1;checks['hitting_equivalence_checks']+=1;checks['witness_checks']+=1
            if v<L:true.append(len(T))
        lower=len(disjoint_witnesses(c,w,B,L)); _,E,_=audit(c,w,B)
        if min(E)>=L:lower=max(lower,2)
        v,pol=policies(c,w,B,n);upper=n
        for order,vals in pol.values():
            for k,(i,z) in enumerate(zip(order,vals),1):
                assert z==max(x for S,x in feasible if S.isdisjoint(order[:k]));checks['policy_path_checks']+=1
                if z<L:upper=min(upper,k)
        assert lower<=min(true)<=upper;checks['minimum_cardinality_brackets']+=1;checks['instances']+=1
    # Increasing returns and decreasing returns counterexamples.
    for c,w,B,expected in [([1,1],[1,1],1,False),([1,1,2],[2,2,3],2,True)]:
        v=residual(c,w,B);f=lambda S:v-residual(c,w,B,S)
        lhs=f([0])+f([1]);rhs=f([0,1])+f([])
        assert (lhs>rhs if expected else lhs<rhs)
    return checks

def main(data):
    checks=verify();ds=extract(data);rows=[];bounds=[];witness_log=[]
    for view,d in ds.items():
        fn,col=SRC[view];raw=pd.read_csv(next(data.rglob(fn)),dtype=str)[col]
        for H in range(H0[view]-2,H0[view]+3):
            _,x,c,_,_,*_=instance(d,H);w,scale=scaled_weights(raw.loc[x.index].tolist());C=sum(map(int,w));n=len(c);B=n//10
            V,P=policies(c,w,B,10);assert V>0
            _,E,_=audit(c,w,B)
            for name,(order,values) in P.items():
                for k in [1,2,5,10]:
                    ev=values[k-1]; assert ev==residual(c,w,B,order[:k])
                    rows.append({'view':view,'H':H,'n':n,'B':B,'policy':name,'k':k,'residual_pct':100*float(F(ev,C)),'reduction_pp':100*float(F(V-ev,C)),'relative_reduction_pct':100*float(F(V-ev,V))})
            for eta in [F(95,100),F(80,100)]:
                L=eta*V;W=disjoint_witnesses(c,w,B,L);lb=len(W)
                if min(E)>=L:lb=max(lb,2)
                options=[(k,name,order[:k],v) for name,(order,values) in P.items() for k,v in enumerate(values,1) if v<L]
                ub,name,T,rv=min(options,key=lambda a:(a[0],a[1])) if options else (None,None,None,None)
                assert ub is None or lb<=ub
                # An attained minimum requires a lower and an upper witness of equal cardinality.
                bounds.append({'view':view,'H':H,'n':n,'B':B,'severity_fraction':float(eta),'disjoint_witnesses':len(W),'lower_bound':lb,'upper_bound':ub,'minimum_certified':bool(ub is not None and lb==ub),'upper_policy':name,'residual_pct':None if rv is None else 100*float(F(rv,C))})
                # row ordinals are reproducible, not names; include exact rational target and values.
                witness_log.append({'view':view,'H':H,'severity_fraction':str(eta),'target_loss_scaled':str(L),'scale':scale,'B':B,'n':n,'worst_scaled':V,'sum_capacity_scaled':C,'disjoint_severe_source_row_ordinals':[[int(x.index[i])+1 for i in S] for S in W],
                    'no_single_blocker':min(E)>=L,'upper_blocker_source_row_ordinals':None if T is None else [int(x.index[i])+1 for i in T],'upper_residual_scaled':rv})
    pd.DataFrame(rows).to_csv(OUT/'R06_set_policy.csv',index=False);pd.DataFrame(bounds).to_csv(OUT/'R06_blocker_bounds.csv',index=False)
    (OUT/'R06_blocker_witnesses.json').write_text(json.dumps(witness_log,indent=2)+'\n')
    checks.update({'empirical_view_horizon_cases':20,'policy_comparisons':len(rows),'blocker_brackets':len(bounds),'certified_minima':sum(r['minimum_certified'] for r in bounds)})
    (OUT/'R06_verification.json').write_text(json.dumps(checks,indent=2)+'\n')
    print(checks)
    print(pd.DataFrame(rows).query('k==5 and ((H==2030 and view!="Hydrogen") or (H==2027 and view=="Hydrogen"))').to_string(index=False))
    print(pd.DataFrame(bounds).query('(H==2030 and view!="Hydrogen") or (H==2027 and view=="Hydrogen")').to_string(index=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True,type=Path);main(p.parse_args().data)
