"""R09 vintage-held-out exact BHF/IHFI review policies and partial-label audit."""
import argparse,collections,csv,itertools,json,math,sys,time
from pathlib import Path
from fractions import Fraction as F
import numpy as np,pandas as pd
Q=Path(__file__).resolve().parent;sys.path.insert(0,str(Q/'toolkit'))
from bhf_toolkit import scaled_weights,curve,concentration
from bhf_toolkit.grouped import grouped_curve
from bhf_toolkit.followup import canonical_witness_area,conditional_bounds
from scipy.stats import spearmanr
BASE=['size','proximity','ratio'];POL=['BHF_ind','IHFI_ind','BHF_group','IHFI_group']
def valid_score(v):return float(v) if np.isfinite(v) else None
def test_exact():
    rng=np.random.default_rng(909); ct=collections.Counter()
    for it in range(180):
        n=int(rng.integers(1,9));c=list(map(int,rng.integers(1,6,n)));w=list(map(int,rng.integers(1,21,n)));g=list(map(int,rng.integers(0,4,n)));B=int(rng.integers(0,22))
        sets={a:[i for i,x in enumerate(g) if x==a] for a in dict.fromkeys(g)}
        enumer=[]
        for ds in itertools.product(*[sorted({0,*[c[i] for i in ix]}) for ix in sets.values()]):
            mask=[False]*n;b=0
            for d,ix in zip(ds,sets.values()):
                b+=len(ix)*d
                for i in ix:mask[i]=c[i]<=d
            v=sum(w[i] for i,j in enumerate(mask) if j);enumer.append((b,v,mask))
        a,m,k=canonical_witness_area(c,w,g,B);exp=[max(z for b,z,_ in enumer if b<=j) for j in range(B+1)]
        assert list(a)==exp and np.array_equal(a,grouped_curve(c,w,g,B))
        assert sum(z for z,j in zip(w,m) if j)==exp[-1];assert sum(x*y for x,y in zip(w,k))==sum(exp[:-1])
        a2,_,_=canonical_witness_area(c,w,list(range(n)),B);assert np.array_equal(a2,curve(c,w,B))
        lab=['AD?'[z] for z in rng.integers(0,3,n)]
        valid=[(b,v) for b,v,m in enumer if all(l=='?' or (l=='D')==m[i] for i,l in enumerate(lab))]
        f=conditional_bounds(c,w,g,lab,None)
        assert f['feasible']==bool(valid)
        if valid:
            assert (f['min_budget'],f['lower'],f['upper'])==(min(b for b,v in valid),min(v for b,v in valid),max(v for b,v in valid))
        for bb in range(B+1):
            vv=[v for b,v in valid if b<=bb]
            h=conditional_bounds(c,w,g,lab,bb)
            assert h['feasible']==bool(vv)
            if vv:assert (h['lower'],h['upper'])==(min(vv),max(vv))
            ct['partial_label_budget_checks']+=1
        # exhaustive independent missing assignments: paired difference and capture fraction
        p=rng.random(n)<.5;q=rng.random(n)<.5;y=np.array(lab);wd=np.array(w);l,u=diffbounds(wd,y,p,q)
        unknown=np.flatnonzero(y=='?');all_diffs=[];rates=[]
        for bits in itertools.product([0,1],repeat=len(unknown)):
            late=y=='D';late[unknown]=bits
            all_diffs.append(int(np.sum(wd*late*(p.astype(int)-q.astype(int)))))
            total=np.sum(wd*late)
            if total:rates.append(np.sum(wd*late*p)/total)
        assert l==min(all_diffs) and u==max(all_diffs)
        m=metrics(wd,y,p)
        if rates:
            assert abs(m['capture_fraction_lower']-min(rates))<1e-12 and abs(m['capture_fraction_upper']-max(rates))<1e-12,(m,rates)
        ct['partial_assignment_checks']+=len(all_diffs)
        ct['synthetic_instances']+=1;ct['brute_group_configurations']+=len(enumer);ct['curve_budget_equalities']+=2*(B+1)
    return ct
def metrics(w,y,mask):
    D=y=='D';U=y=='?'
    d=int(w[D].sum());u=int(w[U].sum());a=int(w[D&mask].sum());b=int(w[U&mask].sum())
    lo_den=d+u-b;hi_den=d+b
    # If no late is admissible in the lower construction but positive late is possible,
    # every positive-late completion then has all its late records selected.
    lo=a/lo_den if lo_den else (1.0 if b else None)
    hi=(a+b)/hi_den if hi_den else (0.0 if u-b else None)
    return dict(captured_definite=a,captured_upper=a+b,capture_fraction_lower=lo,capture_fraction_upper=hi)
def diffbounds(w,y,a,b):
    d=a.astype(np.int64)-b.astype(np.int64);o=w*d;v=int(o[y=='D'].sum());u=o[y=='?']
    return v+int(u[u<0].sum()),v+int(u[u>0].sum())
def ranks(c,w,g,B):
    n=len(c);ix=list(range(n));ratio=[F(int(w[i]),int(c[i])) for i in ix]
    R={'size':sorted(ix,key=lambda i:(-int(w[i]),i)),
       'proximity':sorted(ix,key=lambda i:(int(c[i]),-int(w[i]),i)),
       'ratio':sorted(ix,key=lambda i:(-ratio[i],i))}
    vf={};scores={}
    for name,gg in [('ind',ix),('group',g)]:
        a,mask,counts=canonical_witness_area(c,w,gg,B)
        v=np.array([int(w[i]) if mask[i] else 0 for i in ix],dtype=np.int64)
        z=np.array([int(w[i])*int(counts[i]) for i in ix],dtype=np.int64)
        for kind,s in [('BHF',v),('IHFI',z)]:
            R[kind+'_'+name]=sorted(ix,key=lambda i:(-int(s[i]),-ratio[i],i))
            scores[kind+'_'+name]=s
        vf['worst_'+name]=int(a[-1])/int(w.sum())
        vf['ihfi_'+name]=sum(map(int,a[:-1]))/(B*int(w.sum())) if B else 0.0
    return R,vf,scores
def boot(w,y,g,masks,seed):
    ids,iv=np.unique(g,return_inverse=True);ng=len(ids);r=np.random.default_rng(seed)
    denom=np.bincount(iv,weights=w,minlength=ng);inds=r.integers(0,ng,size=(1000,ng));den=denom[inds].sum(axis=1)
    arr={}
    for pol in POL:
        for ref in BASE:
            d=w*(y=='D')*(masks[pol].astype(int)-masks[ref].astype(int))
            plant=np.bincount(iv,weights=d,minlength=ng)
            val=plant[inds].sum(axis=1)/den*100
            arr[(pol,ref)]=[float(x) for x in np.quantile(val,[.025,.975])]
    return arr
def main(data,out):
    out.mkdir(parents=True,exist_ok=True)
    tab=pd.read_csv(data/'R09_followup_records.csv',dtype={'generator_id':str,'plant_id':str,'capacity_MW':str},keep_default_na=False)
    assert not tab.duplicated(['baseline_year','horizon_months','plant_id','generator_id']).any()
    tab['numeric_plant']=tab.plant_id.astype(int);tab=tab.sort_values(['baseline_year','horizon_months','numeric_plant','generator_id'])
    cts=test_exact();summary=[];comparisons=[];rankingrows=[];groups=[];cross=[];concs=[];rank_tests=0;beg=time.time()
    # Calibration only from mature annual outcomes, same horizon, baseline years
    # whose endpoint+1 <= test baseline year. Earliest cases fallback fixed beta.
    primary=tab[tab.primary_march==1]
    hist={}
    for (y,h),r in primary.groupby(['baseline_year','horizon_months']):
        hist[y,h]=(F(int(r.loc[r.outcome=='D','crossing_months'].sum()),len(r)),
                   F(int(r.loc[r.outcome!='A','crossing_months'].sum()),len(r)))
    def median(xs):
        a=sorted(xs);k=len(a)//2
        return a[k] if len(a)%2 else (a[k-1]+a[k])/2
    def evaluate_case(rx,cohort,y,h,budget_mode='all'):
        nonlocal rank_tests
        r=rx.copy();n=len(r)
        if n<1:return
        w,scale=scaled_weights(r.capacity_MW.tolist());w=w.astype(np.int64)
        c=r.crossing_months.to_numpy(dtype=np.int64);g=r.plant_id.to_numpy();lab=r.outcome.to_numpy();tot=int(w.sum())
        if cohort=='loose_technology':lab=r.loose_technology_outcome.to_numpy()
        d=w[lab=='D'].sum();u=w[lab=='?'].sum();a=w[lab=='A'].sum()
        train=[(yy,hh) for (yy,hh) in hist if hh==h and yy+h//12+1<=y]
        assert all(yy+h//12+1<=y for yy,hh in train)
        L=median([hist[j][0] for j in train]) if train else F(6,5)
        U=median([hist[j][1] for j in train]) if train else F(6,5)
        budgets={'learned':int(L*n),'learned_upper':int(U*n),'fixed05':int(F(3,5)*n),'fixed10':int(F(6,5)*n),'fixed20':int(F(12,5)*n),'fixed50':6*n}
        if budget_mode!='all':budgets={'learned':budgets['learned']}
        cg=conditional_bounds(c,w,g,lab);ci=conditional_bounds(c,w,list(range(n)),lab)
        assert ci['lower']==int(d) and ci['upper']==int(d+u)
        nmiss=int(np.sum(lab=='D'));nunk=int(np.sum(lab=='?'))
        numgroups=len(set(g));crossing_lower=int(c[lab=='D'].sum());crossing_upper=int(c[lab!='A'].sum())
        assert ci['min_budget']==crossing_lower
        conf=cg['conflicts'];assert all(t[1]>1 for t in conf)
        conc=concentration(w)
        summary.append(dict(baseline=y,horizon=h,cohort=cohort,records=n,plants=numgroups,capacity_MW=tot/scale,known_late_n=nmiss,unknown_n=nunk,completed_n=n-nmiss-nunk,
                            definite_late_MW=int(d)/scale,unknown_MW=int(u)/scale,confirmed_commissioned_MW=int(a)/scale,shortfall_lo_pct=100*d/tot,shortfall_hi_pct=100*(d+u)/tot,
                            lower_crossing_budget=crossing_lower,upper_crossing_budget=crossing_upper,group_conflict_plants=len(conf),group_conflict_records=sum(t[1] for t in conf),group_conflict_MW=sum(t[2] for t in conf)/scale,
                            group_compatible=cg['feasible'],group_min_budget=cg['min_budget'],group_shortfall_lo_MW=None if cg['lower'] is None else cg['lower']/scale,group_shortfall_hi_MW=None if cg['upper'] is None else cg['upper']/scale,
                            train_years=';'.join(str(j[0]) for j in sorted(train)),calibration_fallback=not train,learned_B=budgets['learned'],learned_upper_B=int(U*n),HHI=conc['HHI'],Gini=conc['Gini']))
        if cohort=='primary':
            for gr,k,v in conf:groups.append(dict(baseline=y,horizon=h,plant_id=gr,n=k,capacity_MW=v/scale))
        # Cohort group compatibility is a model audit, not a forecast.
        rank_cache={}
        for bm,B in budgets.items():
            if B not in rank_cache:rank_cache[B]=ranks(c,w,g,B)
            R,vf,sc=rank_cache[B]
            bb=conditional_bounds(c,w,g,lab,B);bi=conditional_bounds(c,w,list(range(n)),lab,B)
            concs.append(dict(baseline=y,horizon=h,cohort=cohort,budget_mode=bm,B=B,**vf,ind_label_feasible=bi['feasible'],group_label_feasible=bb['feasible'],ind_cond_upper_MW=None if bi['upper'] is None else bi['upper']/scale,group_cond_upper_MW=None if bb['upper'] is None else bb['upper']/scale))
            if cohort=='primary' and bm=='learned':
                # Private row-level audit: ranking scores, exact witness and dates in linked table.
                order={p:np.argsort(np.array(v)) + 1 for p,v in R.items()}
                for i,(_,row) in enumerate(r.iterrows()):
                    rankingrows.append(dict(baseline=y,horizon=h,plant_id=row.plant_id,generator_id=row.generator_id,B=B,
                                            **{p+'_rank':int(v[i]) for p,v in order.items()},
                                            **{p+'_score':int(v[i]) for p,v in sc.items()},capacity_scale=scale))
            ks={'pct05':math.ceil(.05*n),'pct10':math.ceil(.10*n),'pct20':math.ceil(.20*n),'K10':min(10,n),'K25':min(25,n),'K50':min(50,n)}
            if budget_mode!='all':ks={'pct10':ks['pct10']}
            for km,K in ks.items():
                masks={p:np.isin(np.arange(n),rank[:K]) for p,rank in R.items()}
                assert all(m.sum()==K for m in masks.values())
                mm={p:metrics(w,lab,m) for p,m in masks.items()}
                best=max(BASE,key=lambda p:mm[p]['captured_definite'])
                bs=boot(w,lab,g,masks,20261225+y*100+h) if cohort=='primary' and bm=='learned' and km=='pct10' else {}
                for p in POL+BASE:
                    bnd=mm[p]
                    row=dict(baseline=y,horizon=h,cohort=cohort,budget_mode=bm,B=B,K_mode=km,K=K,policy=p,**vf,
                             capacity_MW=tot/scale,definite_late_MW=int(d)/scale,unknown_MW=int(u)/scale,
                             captured_definite_MW=bnd['captured_definite']/scale,captured_upper_MW=bnd['captured_upper']/scale,
                             capture_fraction_lower=bnd['capture_fraction_lower'],capture_fraction_upper=bnd['capture_fraction_upper'],
                             strongest_observed_baseline=best)
                    if p in POL:
                        for ref in BASE:
                            low,high=diffbounds(w,lab,masks[p],masks[ref])
                            delta=bnd['captured_definite']-mm[ref]['captured_definite']
                            assert low<=delta<=high
                            rank_tests+=1
                            row['delta_'+ref+'_MW']=delta/scale;row['delta_'+ref+'_lo_MW']=low/scale;row['delta_'+ref+'_hi_MW']=high/scale
                            if bs:row['boot_'+ref+'_lo_pp'],row['boot_'+ref+'_hi_pp']=bs[p,ref]
                        row['delta_best_MW']=row['delta_'+best+'_MW'];row['delta_best_lo_MW']=row['delta_'+best+'_lo_MW'];row['delta_best_hi_MW']=row['delta_'+best+'_hi_MW']
                    comparisons.append(row)
        print('CASE',y,h,cohort,'n',n,'B',budgets['learned'],'loss',round(100*d/tot,2),round(100*(d+u)/tot,2),'groups conflicts',len(conf),flush=True)
    for (y,h),r in tab.groupby(['baseline_year','horizon_months']):
        p=r[r.primary_march==1]
        evaluate_case(p,'primary',int(y),int(h))
        evaluate_case(r,'january_sensitivity',int(y),int(h),'learned')
        if (p.loose_technology_outcome!=p.outcome).any():evaluate_case(p,'loose_technology',int(y),int(h),'learned')
        for type_ in ['first_seen','recurring']:
            sub=p[p.first_seen_status==type_]
            if len(sub):evaluate_case(sub,type_,int(y),int(h),'learned')
    def save(name,rows,path=out):
        pd.DataFrame(rows).to_csv(path/name,index=False,float_format='%.10g')
    save('R09_cohort_summary.csv',summary);save('R09_policy_metrics.csv',comparisons);save('R09_budget_certificates.csv',concs)
    save('R09_private_rankings.csv',rankingrows,data);save('R09_group_conflicts.csv',groups,data)
    # Monthly registry corroboration, annual outcomes labeled and all unknown retained
    for (y,h),p in primary.groupby(['baseline_year','horizon_months']):
        w=p.capacity_MW.astype(float);annual=p.outcome;monthly=p.monthly_outcome
        for label,mask in [('both_known',(annual!='?')&(monthly!='?')),('same_known',(annual!='?')&(annual==monthly)),('disagree_known',(annual!='?')&(monthly!='?')&(annual!=monthly)),('annual_only',(annual!='?')&(monthly=='?')),('monthly_only',(annual=='?')&(monthly!='?')),('both_unknown',(annual=='?')&(monthly=='?'))]:
            cross.append(dict(baseline=y,horizon=h,category=label,n=int(mask.sum()),MW=float(w[mask].sum())))
    save('R09_monthly_corroboration.csv',cross)
    cts['paired_difference_bound_assertions']=rank_tests;cts['empirical_primary_cases']=sum(r['cohort']=='primary' for r in summary);cts['policy_rows']=len(comparisons);cts['cohort_rows']=len(summary)
    (out/'R09_verification.json').write_text(json.dumps(dict(cts),indent=2)+'\n')
    # Aggregate only. Includes all comparisons used by app, no record IDs.
    df=pd.DataFrame(comparisons);su=pd.DataFrame(summary)
    core=df[(df.cohort=='primary')&(df.K_mode.isin(['pct05','pct10','pct20','K10','K25','K50']))]
    (out/'R09_app_data.json').write_text(json.dumps({'cohorts':json.loads(su[su.cohort=='primary'].to_json(orient='records')),'policies':json.loads(core.to_json(orient='records'))},separators=(',',':'))+'\n')
    print('VERIFICATION',dict(cts),'seconds',time.time()-beg,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,default=Q/'private_followup');ap.add_argument('--out',type=Path,default=Q/'results');v=ap.parse_args();main(v.data,v.out)
