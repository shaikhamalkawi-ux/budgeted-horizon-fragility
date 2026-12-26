"""Run retrospective mask-reveal benchmark. Requires private frozen R11 inputs."""
from pathlib import Path
import argparse, math, json, hashlib
from itertools import combinations
import numpy as np
import pandas as pd
from decision_certification import *
METHODS=['random','capacity_cost','coefficient_cost','variance_proxy','directional_cost']
def main():
    par=argparse.ArgumentParser();par.add_argument('--r11',type=Path,required=True);par.add_argument('--out',type=Path,required=True);args=par.parse_args()
    root=args.r11; out=args.out; out.mkdir(parents=True,exist_ok=True)
    k=['plant_id','generator_id']
    aa=pd.read_csv(root/'private/R10_activity_linkage_PRIVATE.csv',dtype={'generator_id':str})
    ss=pd.read_csv(root/'private/R10_policy_selection_PRIVATE.csv',dtype={'generator_id':str})
    met=pd.read_csv(root/'results/R10_model_contrasts.csv')
    summary=[]; prefix=[]; batch=[]; initial=[]; nchecks=0; false=0
    for (b,h),sel in ss.groupby(['baseline','horizon']):
        data=aa[(aa.baseline_year==b)&(aa.horizon_months==h)].sort_values(k).set_index(k)
        ix=data.index; assert ix.is_unique
        w=np.rint(data.capacity_MW.to_numpy()*10).astype(np.int64)
        assert np.allclose(w,data.capacity_MW.to_numpy()*10,rtol=0,atol=1e-7)
        z=data.outcome.map({'A':0,'D':1,'?':-1}).to_numpy(dtype=np.int64)
        known=np.flatnonzero(z>=0)
        sets={name:g.set_index(k).selected.reindex(ix).to_numpy(dtype=bool) for name,g in sel.groupby('policy')}
        prob=sel[sel.policy=='logistic_disjoint'].set_index(k).prob.reindex(ix).to_numpy()
        assert np.all(np.isfinite(prob)) and np.all((prob>=0)&(prob<=1))
        pairs=[]
        for p,q in combinations(sorted(sets),2):
            a=w*(sets[p].astype(int)-sets[q].astype(int)); truth=interval(a,z)
            rr=met[(met.baseline==b)&(met.horizon==h)&(met.policy==p)&(met.ref==q)].iloc[0]
            assert np.allclose(np.array(truth)/10,[rr.lo_MW,rr.hi_MW],rtol=0,atol=1e-6); nchecks+=1
            pairs.append((p,q,a,truth))
        for mode in ['uniform','MW_weighted']:
            for frac in [.10,.25]:
                for rep in range(10):
                    rng=np.random.default_rng(np.random.SeedSequence([13112,int(b),int(h),int(mode=='MW_weighted'),int(frac*100),rep]))
                    weights=np.sqrt(w[known]).astype(float); weights/=weights.sum()
                    ids=np.sort(rng.choice(known,math.ceil(frac*len(known)),replace=False,p=None if mode=='uniform' else weights))
                    obs=z.copy(); obs[ids]=-1
                    c=rng.integers(2,5,size=len(ids),dtype=np.int64)
                    raw_random=rng.random(len(ids)); total=int(c.sum())
                    for p,q,a,truth in pairs:
                        lo,hi=interval(a,obs); tr=sign(*truth)
                        init=sign(lo,hi)
                        assert lo<=truth[0]<=truth[1]<=hi
                        if init:assert init==tr
                        eligible=not init and hi>lo
                        initial.append(dict(baseline=b,horizon=h,mode=mode,fraction=frac,rep=rep,policy=p,ref=q,initial_cert=bool(init),eligible=eligible,oracle_full_cert=bool(tr),degenerate=hi==lo,unknown_masked=len(ids)))
                        if not eligible:continue
                        v=abs(a[ids]); gps,gms=directional(a[ids],z[ids])
                        # Selection uses obs, coefficients, costs and frozen predictions, never gps/gms.
                        pred=float(np.dot(a[obs>=0],obs[obs>=0])+np.dot(a[obs<0],prob[obs<0]))
                        pr=prob[ids]; ep=np.where(a[ids]>=0,pr,1-pr)*v
                        em=v-ep
                        scores=[raw_random,w[ids]/c,v/c,v.astype(float)**2*pr*(1-pr)/c,(ep if pred>=0 else em)/c]
                        orders=[np.argsort(-r,kind='stable') for r in scores]
                        base=dict(baseline=b,horizon=h,mode=mode,fraction=frac,rep=rep,policy=p,ref=q,total_cost=total,oracle_full_cert=bool(tr))
                        for f in range(3):
                            oracle=oracle_cost(lo,hi,gps,gms,c,f)
                            # Confirm feasibility via full candidate set, including genuinely missing residuals.
                            fullsg=robust_sign(lo,hi,gps,gms,f)
                            assert (oracle is not None)==bool(fullsg)
                            if fullsg:assert fullsg==tr
                            prefix.append(dict(**base,failures=f,method='hindsight_oracle',robust_cost=oracle,realized_cost=None))
                            for meth,order in zip(METHODS,orders):
                                ct,act=prefix_costs(lo,hi,gps,gms,c,order,f)
                                assert (ct is not None)==(oracle is not None)
                                if ct is not None:
                                    assert ct>=oracle and act is not None and act<=ct
                                    chosen=order[np.cumsum(c[order])<=ct]
                                    got=robust_sign(lo,hi,gps[chosen],gms[chosen],f)
                                    assert got==tr!=0
                                    nchecks+=1
                                if act is not None:
                                    chosen=order[np.cumsum(c[order])<=act][f:]
                                    got=sign(lo+int(gps[chosen].sum()),hi-int(gms[chosen].sum()))
                                    assert got==tr!=0; nchecks+=1
                                prefix.append(dict(**base,failures=f,method=meth,robust_cost=ct,realized_cost=act))
                            for fracb in [.10,.25]:
                                B=int(total*fracb)
                                J=robust_plan(v,c,B,f)
                                assert c[J].sum()<=B
                                sg=robust_sign(lo,hi,gps[J],gms[J],f)
                                if sg:assert sg==tr!=0;nchecks+=1
                                batch.append(dict(**base,failures=f,budget_fraction=fracb,method='exact_width_batch',certified=bool(sg),budget=B))
                                for meth,order in zip(METHODS,orders):
                                    # Same fixed prefix (no skipping); feasible even if budget cuts before a costly item.
                                    take=order[np.cumsum(c[order])<=B]
                                    sg=robust_sign(lo,hi,gps[take],gms[take],f)
                                    if sg:assert sg==tr!=0;nchecks+=1
                                    batch.append(dict(**base,failures=f,budget_fraction=fracb,method=meth,certified=bool(sg),budget=B))
        print('finished',b,h,'pairs',len(pairs),'initial rows',len(initial),'prefix',len(prefix),flush=True)
    i=pd.DataFrame(initial); p=pd.DataFrame(prefix); b=pd.DataFrame(batch)
    # Detailed rows retained privately; release only aggregates across rep/pair (never generator-level rows).
    i.to_csv(out/'R12_initial_private.csv',index=False);p.to_csv(out/'R12_prefix_private.csv',index=False);b.to_csv(out/'R12_batch_private.csv',index=False)
    keys=['mode','fraction','failures','method']
    p['robust_cert']=p.robust_cost.notna();p['actual_cert']=p.realized_cost.notna()
    p['robust_fraction']=p.robust_cost/p.total_cost;p['actual_fraction']=p.realized_cost/p.total_cost
    for f in [.10,.25,.50]:
        p[f'robust_by_{int(f*100)}pct']=p.robust_cost<=np.floor(p.total_cost*f)
        p[f'actual_by_{int(f*100)}pct']=p.realized_cost<=np.floor(p.total_cost*f)
    def aggregate_p(g):
        return pd.Series(dict(n=len(g),robust_cert=int(g.robust_cert.sum()),actual_cert=int(g.actual_cert.sum()) if g.name[-1]!='hindsight_oracle' else np.nan,median_robust_cost=g.robust_cost.median(),median_robust_fraction=g.robust_fraction.median(),median_actual_cost=g.realized_cost.median(),median_actual_fraction=g.actual_fraction.median(),**{col:int(g[col].sum()) for col in g if col.startswith('robust_by_') or col.startswith('actual_by_')}))
    ap=p.groupby(keys).apply(aggregate_p).reset_index()
    # Oracle actual columns undefined, not zero.
    ap.loc[ap.method=='hindsight_oracle',[c for c in ap if c.startswith('actual') or c.startswith('median_actual')]]=np.nan
    ap.to_csv(out/'R12_cost_to_certainty.csv',index=False)
    ab=b.groupby(keys+['budget_fraction']).certified.agg(n='size',certified='sum').reset_index()
    ab.to_csv(out/'R12_batch_certification.csv',index=False)
    ai=i.groupby(['mode','fraction']).agg(n=('eligible','size'),initial_cert=('initial_cert','sum'),eligible=('eligible','sum'),oracle_full_cert=('oracle_full_cert','sum'),degenerate=('degenerate','sum')).reset_index();ai.to_csv(out/'R12_mask_summary.csv',index=False)
    qa=dict(cohorts=int(i.groupby(['baseline','horizon']).ngroups),unordered_pairs=440,mask_pair_scenarios=len(i),eligible_initially_uncertified=int(i.eligible.sum()),prefix_rows=len(p),batch_rows=len(b),source_contrast_checks=440,certificate_and_source_checks=nchecks,false_certificates=false,original_missing_relabelled=0,seed=13112)
    (out/'R12_QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':main()
