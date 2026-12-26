"""R11: exact cardinality-failure robust audit; EIA data fixed R10, scenario costs, no new labels."""
from pathlib import Path
from itertools import combinations
from decimal import Decimal
import json, random, math
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
# Values in tenths MW: verify the input resolution before use.
def units(w):
    x=Decimal(str(w))*10
    assert x==x.to_integral_value(),w
    return int(x)
def gain(v,ids,f):
    q=sorted((v[i] for i in ids),reverse=True)
    return sum(q[f:])
def optimum(v,c,b,f):
    # Enumerate threshold values, DP with modified values min(v,t).
    best=(-1,())
    for t in sorted({0,*v}):
        dp=[(0,()) for _ in range(b+1)]
        for i,(a,k) in enumerate(zip(v,c)):
            if not a: continue
            for j in range(b,k-1,-1):
                z=dp[j-k][0]+min(a,t)
                if z>dp[j][0]: dp[j]=(z,dp[j-k][1]+(i,))
        z,ids=dp[b]; q=z-f*t
        if q>best[0]:best=(q,ids)
    assert best[0]==gain(v,best[1],f)
    return best
def greedy(v,c,b,raw):
    chosen=[]
    for i in sorted(range(len(v)),key=lambda i:(-raw[i]/c[i],-raw[i],i)):
        if raw[i]>0 and c[i]<=b: chosen.append(i); b-=c[i]
    return tuple(chosen)
def run():
    r=random.Random(1312026)
    checks=0
    for _ in range(180):
        n=r.randint(1,10); v=[r.randint(0,40) for _ in range(n)]; c=[r.randint(1,4) for _ in range(n)]
        b=r.randint(0,sum(c)); f=r.randint(0,3)
        val,ids=optimum(v,c,b,f)
        feasible=[s for m in range(n+1) for s in combinations(range(n),m) if sum(c[i] for i in s)<=b]
        # Independent enumeration of adversarial failed subsets, not the sorted-tail formula.
        def independent(s):
            return min(sum(v[i] for i in s if i not in F) for k in range(min(f,len(s))+1) for F in combinations(s,k))
        truth=max(map(independent, feasible)); assert truth==val; checks+=1
        assert sum(c[i] for i in ids)<=b; checks+=1
        assert independent(ids)==val; checks+=1
        assert val<=optimum(v,c,b,0)[0]; checks+=1
        k=r.randint(0,n); uniform=sorted(range(n),key=lambda i:-v[i])[:k]
        assert independent(uniform)==optimum(v,[1]*n,k,f)[0]; checks+=1
    a=pd.read_csv(ROOT/'private/R10_activity_linkage_PRIVATE.csv',dtype={'generator_id':str})
    s=pd.read_csv(ROOT/'private/R10_policy_selection_PRIVATE.csv',dtype={'generator_id':str})
    s=s[s.selected]
    metrics=pd.read_csv(ROOT/'results/R10_model_contrasts.csv')
    reason_cost={'missing_key':3,'actual_at_or_before_baseline':2,'technology_conflict':4}
    rows=[]
    for (b,h), ass in a[a.outcome=='?'].groupby(['baseline_year','horizon_months']):
        sel=s[(s.baseline==b)&(s.horizon==h)]
        if sel.empty:continue
        # No endpoint relabeling. Scenario reason is known at retrospective adjudication stage.
        keys=list(zip(ass.plant_id,ass.generator_id))
        w=[units(x) for x in ass.capacity_MW]
        costs=[reason_cost[x] for x in ass.reason]
        sets={p:set(zip(g.plant_id,g.generator_id)) for p,g in sel.groupby('policy')}
        assert len(sets)==11
        for p,q in combinations(sorted(sets),2):
            v=[w[i] if ((key in sets[p])!=(key in sets[q])) else 0 for i,key in enumerate(keys)]
            ref=metrics[(metrics.baseline==b)&(metrics.horizon==h)&(metrics.policy==p)&(metrics.ref==q)].iloc[0]
            assert abs((ref.hi_MW-ref.lo_MW)-sum(v)/10)<1e-6
            for budget_fraction in (.10,.25):
                budget=3*math.ceil(budget_fraction*len(keys))
                g=greedy(v,costs,budget,v); m=greedy(v,costs,budget,w)
                ideal=optimum(v,costs,budget,0)[1]
                for f in (0,1,2):
                    opt, ids=optimum(v,costs,budget,f)
                    vals=[gain(v,k,f) for k in (g,m,ideal)]
                    assert opt>=max(vals)
                    rows.append(dict(baseline=b,horizon=h,policy=p,ref=q,unknown=len(keys),relevant=sum(x>0 for x in v),width_MW=sum(v)/10,fraction=budget_fraction,budget_units=budget,failures=f,opt_MW=opt/10,coefficient_per_cost_MW=vals[0]/10,size_per_cost_MW=vals[1]/10,perfect_success_plan_MW=vals[2]/10,selected_n=len(ids),selected_cost=sum(costs[i] for i in ids)))
    df=pd.DataFrame(rows)
    df.to_csv(ROOT/'results/R11_robust_audit_scenarios.csv',index=False)
    nonzero=df[df.width_MW>0].copy()
    for c in ['opt','coefficient_per_cost','size_per_cost','perfect_success_plan']:
        nonzero[c+'_fraction']=nonzero[c+'_MW']/nonzero.width_MW
    summary=nonzero.groupby(['fraction','failures']).agg(pairs=('width_MW','size'),opt_mean=('opt_fraction','mean'),greedy_mean=('coefficient_per_cost_fraction','mean'),size_mean=('size_per_cost_fraction','mean'),perfect_mean=('perfect_success_plan_fraction','mean'),opt_positive=('opt_MW',lambda s:int((s>0).sum()))).reset_index()
    for c in ['coefficient_per_cost','size_per_cost','perfect_success_plan']:
        diff=(nonzero.opt_MW-nonzero[c+'_MW'])>1e-8
        summary=summary.merge(nonzero.assign(wins=diff).groupby(['fraction','failures']).wins.sum().reset_index(name='beats_'+c),on=['fraction','failures'])
    summary.to_csv(ROOT/'results/R11_robust_audit_summary.csv',index=False)
    result=dict(synthetic_instances=180,independent_checks=checks,scenario_rows=len(df),fixed_unordered_pairs=len(df)//6,nonzero_pairs=len(nonzero)//6,costs=reason_cost,empirical_label_changes=0,notes='Scenario costs and failure caps are hypothetical; no measured costs or successful new evidence claims.')
    (ROOT/'results/R11_robust_audit_QA.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2)); print(summary.to_string(index=False))
    print(nonzero.sort_values('opt_MW',ascending=False).head(10).to_string(index=False))
if __name__=='__main__':run()
