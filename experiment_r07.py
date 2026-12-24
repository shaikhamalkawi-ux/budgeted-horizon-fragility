"""New EIA-860M source experiments: exact calendar precision and threshold membership.
Data projections are the historical Planned sheets, not physical commitments.
"""
import argparse,csv,hashlib,itertools,json,collections,sys
from pathlib import Path
from fractions import Fraction as F
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P/'toolkit'))
from bhf_toolkit import scaled_weights,curve,audit,critical,ihfi,inverse_area,stratified_coupling_bounds
from bhf_toolkit.calendar import costs,envelope,flags,normalized_integral

EXPECTED={'dec24':'a444cb8aaaf0249b630cb7288c9ffce1e59f38e86a5dfd90250e0cd2c51ae4ce','jun25':'5eb63be53607405ff3438f516a18965da5c23af7217b24d605a3a4745e56d66a','dec25':'0d6b7eca56000300c65d6edbeb882810d1843f2fe4d9b22ac43e8ce8d3a9f90c'}
# The previously published analytical cohort is only a check, never fitted.
MATCHED_HASH="9f5dd1652fd651a155a37b88f4530a82998f3fc3c616c0eda13dd44677bae3f0"

def key(r):return r['Plant ID'],r['Generator ID']
def zyear(r):return int(r['Planned Operation Year'])
def zmonth(r):return int(r['Planned Operation Month'])
def read(data):
    D={}
    for k,h in EXPECTED.items():
        p=data/'source_eia'/f'EIA_{k}_Planned_factual_fields.csv'
        if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(f'EIA projection hash mismatch: {k}')
        rows=list(csv.DictReader(p.open(encoding='utf-8',newline='')))
        counts=collections.Counter(map(key,rows));assert all(a and b for a,b in counts) and all(v==1 for v in counts.values())
        assert all(1<=zmonth(x)<=12 and zyear(x)>0 and F(x['Nameplate Capacity (MW)'])>0 for x in rows)
        D[k]={key(r):r for r in rows}
    return D

def pair(D,a,b):
    A,B=D[a],D[b]
    return [(A[k],B[k]) for k in sorted(A.keys()&B.keys(),key=lambda k:(int(k[0]),k[1])) if A[k]['Status']==B[k]['Status']]

def check_legacy(data,rows):
    p=data/'EIA_933_Gases_frozen.csv'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==MATCHED_HASH
    old=list(csv.DictReader(p.open(encoding='utf-8',newline='')))
    mapold={(r['Plant_ID'],r['Generator_ID']):r for r in old};assert len(old)==len(mapold)==len(rows)==933
    count=0
    for a,b in rows:
        x=mapold[key(a)]
        pairs=[(a['Plant Name'],x['Plant_Name_Dec2024']),(a['Plant State'],x['Plant_State']),(a['Technology'],x['Technology']),(a['Status'],x['Status_Dec2024']),(b['Status'],x['Status_Dec2025']),(zmonth(a),int(x['Planned_Month_Dec2024'])),(zyear(a),int(x['Planned_Year_Dec2024'])),(zmonth(b),int(x['Planned_Month_Dec2025'])),(zyear(b),int(x['Planned_Year_Dec2025'])),(F(a['Nameplate Capacity (MW)']),F(x['Baseline_Nameplate_MW'])),(F(a['Net Summer Capacity (MW)']),F(x['Baseline_Net_Summer_MW']))]
        delta=12*(zyear(b)-zyear(a))+zmonth(b)-zmonth(a)
        pairs += [(delta,int(x['Signed_Revision_Months'])),('later' if delta>0 else 'earlier' if delta<0 else 'unchanged',x['Direction'])]
        for aa,bb in pairs:
            assert aa==bb,(key(a),aa,bb)
            count+=1
    return count

def verify():
    rng=np.random.default_rng(86007);check=collections.Counter()
    for j in range(48):
        g=int(rng.integers(2,5));n=int(rng.integers(1,6));H=2030
        ys=[H-int(x) for x in rng.integers(0,3,n)];w=list(map(int,rng.integers(1,30,n)))
        slots=[None if rng.random()<.65 else int(rng.integers(1,g+1)) for _ in range(n)]
        clo,chi=costs(ys,H,slots,g);B=int(sum(chi));lo,hi=envelope(ys,H,slots,w,B,g)
        subsets=[S for r in range(n+1) for S in itertools.combinations(range(n),r)]
        completions=list(itertools.product(*[range(1,g+1) if s is None else [s] for s in slots]))
        brute=[];check['completion_instances']+=1
        for ss in completions:
            c=[g*(H-y+1)-s+1 for y,s in zip(ys,ss)]
            S=[(sum(c[i] for i in T),sum(w[i] for i in T),T) for T in subsets]
            br=[max(v for cost,v,T in S if cost<=b) for b in range(B+1)];brute.append(br)
            check['enumerated_completions']+=1;check['subset_witnesses']+=len(S)
        z=np.array(brute)
        assert np.array_equal(lo,z.min(axis=0)) and np.array_equal(hi,z.max(axis=0))
        check['exact_extreme_budget_checks']+=2*(B+1)
        # Fixed target, severe attainable for all completions.
        b=int(rng.integers(0,B+1));L=int(lo[b]);L=F(3,4)*L
        if L:
            f=flags(ys,H,slots,w,b,L,g)
            pp=[];nn=[]
            for ss in completions:
                c=[g*(H-y+1)-s+1 for y,s in zip(ys,ss)]
                severe=[set(T) for T in subsets if sum(c[i] for i in T)<=b and sum(w[i] for i in T)>=L]
                assert severe
                pp.append([any(i in T for T in severe) for i in range(n)])
                nn.append([all(i in T for T in severe) for i in range(n)])
            for k,ex in [('possible_all',np.all(pp,axis=0)),('possible_some',np.any(pp,axis=0)),('necessary_all',np.all(nn,axis=0)),('necessary_some',np.any(nn,axis=0))]:
                assert np.array_equal(f[k],ex);check['membership_flag_checks']+=n
        # exact annual equivalence for all fine budgets
        coarse=curve([H-y+1 for y in ys],w,B//g)
        jan=curve([g*(H-y+1) for y in ys],w,B)
        assert np.array_equal(jan,coarse[np.arange(B+1)//g]);check['coarse_equivalence_checks']+=B+1
    return dict(check)

def experiment(data,out):
    out.mkdir(parents=True,exist_ok=True)
    D=read(data);pairs={(a,b):pair(D,a,b) for a,b in [('dec24','jun25'),('jun25','dec25'),('dec24','dec25')]}
    check=verify();check['legacy_field_checks']=check_legacy(data,pairs['dec24','dec25'])
    check['source_rows']={k:len(v) for k,v in D.items()};check['matched_rows']={a+'_'+b:len(v) for (a,b),v in pairs.items()}
    # Baseline-only primary profiles, plus retrospective matched panels at same five year-end horizons.
    cohorts=[('snapshot_'+k,list(v.values()),None) for k,v in D.items()]+[('pair_'+a+'_'+b,[x for x,y in v],{key(x):y for x,y in v}) for (a,b),v in pairs.items()]
    metrics=[];membership=[];chron=[];curves=[];app=[]
    for name,rows,ends in cohorts:
        for H in range(2025,2030):
            inc=[r for r in rows if zyear(r)<=H];n=len(inc);ys=[zyear(r) for r in inc];ms=[zmonth(r) for r in inc]
            w,scale=scaled_weights([r['Nameplate Capacity (MW)'] for r in inc]);C=sum(map(int,w))
            cactual,_=costs(ys,H,ms);lo,hi=costs(ys,H,[None]*n)
            maxB=6*n # beta .5 record-years per incumbent, in record-months
            a=curve(cactual,w,maxB);lower=curve(hi,w,maxB);upper=curve(lo,w,maxB)
            known=[m if int(hashlib.sha256(('|'.join(key(r))).encode()).hexdigest(),16)%2==0 else None for r,m in zip(inc,ms)]
            kl,ku=envelope(ys,H,known,w,maxB)
            gl,gu=stratified_coupling_bounds(cactual,w,ys,maxB)
            tl,tu=stratified_coupling_bounds(cactual,w,[(y,r['Technology']) for y,r in zip(ys,inc)],maxB)
            assert np.all(lower<=kl) and np.all(kl<=a) and np.all(a<=ku) and np.all(ku<=upper)
            assert np.all(lower<=gl) and np.all(gl<=tl) and np.all(tl<=a) and np.all(a<=tu) and np.all(tu<=gu) and np.all(gu<=upper)
            # prove exact equality of January completion and annual coarse envelope on every fine budget.
            ca=curve([H-y+1 for y in ys],w,maxB//12)
            assert np.array_equal(lower,ca[np.arange(maxB+1)//12])
            check['empirical_nesting_checks']=check.get('empirical_nesting_checks',0)+10*(maxB+1)
            check['empirical_coarse_checks']=check.get('empirical_coarse_checks',0)+maxB+1
            for beta in [F(1,20),F(1,10),F(1,5),F(1,2)]:
                B=int(12*beta*n)
                z={'cohort':name,'H':H,'n':n,'capacity_MW':float(F(C,scale)),'beta_years':float(beta),'budget_months':B,'known_half':sum(s is not None for s in known)}
                for nm,arr in [('annual',lower),('monthly',a),('year_only_upper',upper),('partial_lower',kl),('partial_upper',ku),('month_hist_lower',gl),('month_hist_upper',gu),('year_tech_hist_lower',tl),('year_tech_hist_upper',tu)]:
                    x=normalized_integral(arr,w,beta);assert x==inverse_area(arr,C,n,12*beta)
                    z[nm+'_IHFI_pct']=100*float(x);z[nm+'_worst_pct']=100*float(F(int(arr[B]),C))
                    check['inverse_identity_checks']=check.get('inverse_identity_checks',0)+1
                # invert envelope at 10% of capacity: None means not reached within beta=.5 search extent.
                for nm,arr in [('annual',lower),('monthly',a),('year_only_upper',upper)]:
                    b=critical(arr,C,F(1,10));z[nm+'_critical10_months']=b
                metrics.append(z)
                if name.startswith('snapshot') and beta==F(1,10):
                    app.append(z)
                    for q in range(101):
                        b=B*q//100;curves.append({'cohort':name,'H':H,'budget_months':b,'beta_years':float(F(b,12*n)),**{k:100*float(F(int(v[b]),C)) for k,v in [('annual',lower),('monthly',a),('upper',upper),('hist_lower',tl),('hist_upper',tu)]}})
            B=int(F(6,5)*n);L=F(95,100)*int(lower[B])
            if L:
                f=flags(ys,H,[None]*n,w,B,L)
                v,e,aa=audit(cactual,w,B)
                p=[x is not None and x>=L for x in aa];nec=[x<L for x in e]
                for x,y,z in [(f['possible_all'],p,f['possible_some']),(f['necessary_all'],nec,f['necessary_some'])]:
                    assert all(not i or j for i,j in zip(x,y)) and all(not i or j for i,j in zip(y,z))
                check['empirical_membership_nesting_checks']=check.get('empirical_membership_nesting_checks',0)+4*n
                membership.append({'cohort':name,'H':H,'n':n,'B_months':B,'target_pct_capacity':100*float(L/C),**{k:sum(v) for k,v in f.items() if isinstance(v,list)},'possible_actual':sum(p),'necessary_actual':sum(nec)})
            if ends is not None:
                # retrospective reported-date movements; capped positive revision budgets include every cross-out on matched incumbents.
                diff=[12*(zyear(ends[key(r)])-zyear(r))+zmonth(ends[key(r)])-zmonth(r) for r in inc]
                cross=[zyear(ends[key(r)])>H for r in inc];loss=sum(int(x) for x,k in zip(w,cross) if k)
                b=sum(max(0,d) for d in diff);need=sum(int(c) for c,k in zip(cactual,cross) if k);assert need<=b
                # allocating actually observed budget is an identity/containment check, not holdout prediction
                V=int(curve(cactual,w,min(b,int(sum(cactual))))[-1]);assert V>=loss
                chron.append({'cohort':name,'H':H,'n':n,'observed_positive_months':b,'crossing_min_months':need,'cross_out_count':sum(cross),'gross_loss_pct':100*float(F(loss,C)),'envelope_at_observed_budget_pct':100*float(F(V,C))})
    check['empirical_cases']=len(cohorts)*5;check['metric_rows']=len(metrics);check['membership_cases']=len(membership);check['chronological_containment_checks']=len(chron)
    for fn,rows in [('R07_calendar_metrics.csv',metrics),('R07_calendar_membership.csv',membership),('R07_eia_chronology.csv',chron),('R07_calendar_profiles.csv',curves)]:
        pd.DataFrame(rows).to_csv(out/fn,index=False,float_format='%.12g')
    (out/'R07_verification.json').write_text(json.dumps(check,indent=2)+'\n')
    (out/'R07_app_data.json').write_text(json.dumps({'summary':app,'profiles':curves},separators=(',',':'))+'\n')
    print(json.dumps(check,indent=2));print(pd.DataFrame(metrics).query("cohort=='snapshot_dec24' and H==2027 and beta_years==0.1").to_string(index=False))
    print(pd.DataFrame(membership).query("cohort=='snapshot_dec24' and H==2027").to_string(index=False))
if __name__=='__main__':
    x=argparse.ArgumentParser();x.add_argument('--data',type=Path,default=P/'data');x.add_argument('--out',type=Path,default=P/'results');z=x.parse_args();experiment(z.data,z.out)
