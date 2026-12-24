"""R08: exact common-shift restrictions and baseline-only cohort admission.

Source cohorts are fixed before outcomes. No causal or physical scheduling
interpretation is assigned to group labels.
"""
import argparse,collections,csv,hashlib,itertools,json,sys
from decimal import Decimal,InvalidOperation
from fractions import Fraction as F
from pathlib import Path
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P/'toolkit'))
from bhf_toolkit import scaled_weights,curve,ihfi,critical,inverse_area
from bhf_toolkit.grouped import grouped_curve
from experiment_r07 import read as read_eia
from verify_source_ccus import rebuild
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def valid_year(x):
    try:
        d=Decimal(str(x));return int(d) if d.is_finite() and d==int(d) and 1900<=d<=2100 else None
    except (ValueError,InvalidOperation,OverflowError):return None
def valid_w(x):
    try:
        d=Decimal(str(x));return d.is_finite() and d>0
    except (ValueError,InvalidOperation):return False
def verify():
    rng=np.random.default_rng(808);N=collections.Counter()
    for _ in range(150):
        n=int(rng.integers(1,9));c=list(map(int,rng.integers(1,6,n)));w=list(map(int,rng.integers(1,50,n)));g=list(map(int,rng.integers(0,4,n)))
        groups=sorted(set(g));ix=[[i for i,x in enumerate(g) if x==k] for k in groups];m=max(map(len,ix));B=sum(c)*m
        a=grouped_curve(c,w,g,B);v=curve(c,w,B)
        brute=np.zeros(B+1,dtype='int64')
        for d in itertools.product(*[sorted({0,*[c[i] for i in S]}) for S in ix]):
            b=sum(len(S)*k for S,k in zip(ix,d));z=sum(w[i] for S,k in zip(ix,d) for i in S if c[i]<=k)
            if b<=B:brute[b:]=np.maximum(brute[b:],z)
            N['enumerated_group_choices']+=1
        assert np.array_equal(a,brute)
        assert np.all(v[np.arange(B+1)//m]<=a) and np.all(a<=v)
        assert np.array_equal(grouped_curve(c,w,list(range(n)),B),v)
        refined=grouped_curve(c,w,[(x,i%2) for i,x in enumerate(g)],B)
        assert np.all(a<=refined) and np.all(refined<=v);N['refinement_checks']+=2*(B+1)
        assert np.all(a[1:]>=a[:-1]);assert int(a[-1])==sum(w)
        N['synthetic_instances']+=1;N['brute_budget_equalities']+=B+1;N['sandwich_checks']+=2*(B+1);N['singleton_equalities']+=B+1
    return N
def compare(name,H,rec,g,stats,profiles,check):
    inc=[r for r in rec if r['year']<=H]
    if not inc:return
    n=len(inc);w,scale=scaled_weights([r['w'] for r in inc]);C=sum(map(int,w))
    c=[g*(H-r['year']+1)-r.get('slot',1)+1 for r in inc]
    groups=[r['group'] for r in inc];sizes=collections.Counter(groups);m=max(sizes.values())
    K=int(F(1,2)*g*n)
    I=curve(c,w,K);S=grouped_curve(c,w,groups,K)
    assert np.all(I[np.arange(K+1)//m]<=S) and np.all(S<=I)
    check['empirical_sandwich_checks']+=2*(K+1)
    for beta in [F(1,20),F(1,10),F(1,5),F(1,2)]:
        B=int(beta*g*n);ind=ihfi(I,C,n,beta*g);shared=ihfi(S,C,n,beta*g)
        assert ind==inverse_area(I,C,n,beta*g) and shared==inverse_area(S,C,n,beta*g)
        check['inverse_area_checks']+=2
        t={'source':name,'H':H,'slots_per_year':g,'n':n,'groups':len(sizes),'multi_group_records':sum(k for k in sizes.values() if k>1),'max_group_size':m,'capacity':float(F(C,scale)),'beta':float(beta),'B':B,'independent_IHFI_pct':100*float(ind),'shared_IHFI_pct':100*float(shared),'gap_pp':100*float(ind-shared),'independent_worst_pct':100*float(F(int(I[B]),C)),'shared_worst_pct':100*float(F(int(S[B]),C)),'independent_critical10':critical(I,C,F(1,10)),'shared_critical10':critical(S,C,F(1,10))}
        stats.append(t)
        if beta==F(1,10):
            for i in range(101):
                b=B*i//100;profiles.append({'source':name,'H':H,'b':b,'normalized_budget':float(F(b,g*n)),'independent_pct':100*float(F(int(I[b]),C)),'shared_pct':100*float(F(int(S[b]),C))})
def ccus(data,check):
    assert rebuild(data)==(data/'expanded_pairwise_2025_2026.csv').read_bytes()
    ret=[];admission=[];source=[]
    for release in [2025,2026]:
        f=data/'source_ccus'/f'IEA_CCUS_{release}_factual_fields.csv';r=list(csv.DictReader(f.open()))
        ids=collections.Counter(x['ID'] for x in r)
        source.append({'release':release,'rows':len(r),'sha256':sha(f)})
        for view,types in [('capture',{'capture','ccu','full chain'}),('storage',{'storage','t&s','full chain'})]:
            selected=[];count=collections.Counter()
            for x in r:
                if x['Project type'].lower() not in types:continue
                count['view_rows']+=1
                if x['Status'] not in {'Planned','Under construction'}:count['excluded_status']+=1;continue
                count['active_status']+=1
                if not x['ID'] or ids[x['ID']]!=1:count['excluded_identity']+=1;continue
                if not valid_w(x['IEA estimated capacity (Mt CO2/yr)']):count['excluded_capacity']+=1;continue
                count['positive_capacity']+=1
                y=valid_year(x['Operation'])
                if y is None:count['excluded_date']+=1;continue
                count['eligible']+=1
                selected.append({'id':x['ID'],'year':y,'w':x['IEA estimated capacity (Mt CO2/yr)'],'status':x['Status']})
            admission.append({'release':release,'view':view,**{k:count[k] for k in ['view_rows','excluded_status','active_status','excluded_identity','excluded_capacity','positive_capacity','excluded_date','eligible']}})
            for H in range(2028,2033):
                for label,rr in [('baseline_all',selected),('baseline_nonstale',[x for x in selected if x['year']>=release])]:
                    sub=[x for x in rr if x['year']<=H];n=len(sub);w,scale=scaled_weights([x['w'] for x in sub]);C=sum(map(int,w));K=n//2
                    I=curve([H-x['year']+1 for x in sub],w,K)
                    for b in [F(1,20),F(1,10),F(1,5),F(1,2)]:
                        a=ihfi(I,C,n,b);assert a==inverse_area(I,C,n,b);check['ccus_inverse_checks']+=1
                        ret.append({'release':release,'view':view,'cohort':label,'H':H,'n':n,'capacity_MtCO2yr':float(F(C,scale)),'beta':float(b),'IHFI_pct':100*float(a),'critical10_years':critical(I,C,F(1,10))})
                if release==2025:
                    old={x['ID'] for x in csv.DictReader((data/'expanded_pairwise_2025_2026.csv').open())}
                    sub=[x for x in selected if x['id'] in old and x['year']<=H];n=len(sub);w,scale=scaled_weights([x['w'] for x in sub]);C=sum(map(int,w));K=n//2
                    I=curve([H-x['year']+1 for x in sub],w,K)
                    for b in [F(1,20),F(1,10),F(1,5),F(1,2)]:
                        a=ihfi(I,C,n,b);assert a==inverse_area(I,C,n,b);check['ccus_inverse_checks']+=1
                        ret.append({'release':release,'view':view,'cohort':'retrospective_same_status','H':H,'n':n,'capacity_MtCO2yr':float(F(C,scale)),'beta':float(b),'IHFI_pct':100*float(a),'critical10_years':critical(I,C,F(1,10))})
    return ret,admission,source
def main(data,out):
    out.mkdir(parents=True,exist_ok=True);check=verify()
    # Check frozen data files before every run, including the new projection.
    for line in (data/'SHA256SUMS').read_text().splitlines():
        h,p=line.split(maxsplit=1);assert sha(data/p.strip().lstrip('*'))==h,(p,'hash mismatch')
    D=read_eia(data);stats=[];profiles=[]
    for k,rows in D.items():
        rec=[{'year':int(r['Planned Operation Year']),'slot':int(r['Planned Operation Month']),'w':r['Nameplate Capacity (MW)'],'group':r['Plant ID']} for r in rows.values()]
        for H in range(2025,2030):compare('EIA_'+k,H,rec,12,stats,profiles,check)
    p=data/'source_gem/GEM_solar_feb2026_MWac_PV.csv';a=json.loads((p.parent/'GEM_projection_audit.json').read_text());assert sha(p)==a['projection_sha256']
    r=list(csv.DictReader(p.open()));assert len(r)==a['filter_counts']['selected']==len(set(x['phase_id'] for x in r))
    rec=[{'year':int(x['year']),'w':x['capacity_MWac'],'group':x['location_id'],'country':x['country']} for x in r]
    for H in range(2026,2031):compare('GEM_global',H,rec,1,stats,profiles,check)
    # Geographic sensitivity: all countries with at least 100 admitted phases in entire snapshot.
    for k,n in sorted(collections.Counter(x['country'] for x in rec).items()):
        if n>=100:
            for H in range(2026,2031):compare('GEM_'+k,H,[x for x in rec if x['country']==k],1,stats,profiles,check)
    rows,admission,source=ccus(data,check)
    # Regression against recorded prior outputs (decimal CSV display precision).
    # Check all 60 EIA independent metrics and all 40 matched CCUS IHFI values.
    old=pd.read_csv(P/'results/R07_calendar_metrics.csv');old=old.set_index(['cohort','H','beta_years'])
    for t in stats:
        if not t['source'].startswith('EIA_'):continue
        z=old.loc[('snapshot_'+t['source'][4:],t['H'],t['beta'])]
        assert t['n']==z.n and abs(t['capacity']-z.capacity_MW)<1e-7
        assert abs(t['independent_IHFI_pct']-z.monthly_IHFI_pct)<1e-8 and abs(t['independent_worst_pct']-z.monthly_worst_pct)<1e-8
        if t['independent_critical10'] is None:assert pd.isna(z.monthly_critical10_months)
        else:assert t['independent_critical10']==z.monthly_critical10_months
        check['R07_regression_fields']+=5
    old3=pd.read_csv(P/'results/R03_integrated_fragility.csv').set_index(['view','H'])
    for t in rows:
        if t['cohort']!='retrospective_same_status':continue
        z=old3.loc[('CCUS '+t['view'],t['H'])]
        assert t['n']==z.n and abs(t['capacity_MtCO2yr']-float(F(z.capacity)))<1e-8
        assert abs(t['IHFI_pct']-100*z['IHFI_'+str(t['beta'])])<1e-8
        check['R03_regression_fields']+=3
    for fn,rr in [('R08_grouped_metrics.csv',stats),('R08_grouped_profiles.csv',profiles),('R08_CCUS_baseline_metrics.csv',rows),('R08_CCUS_admission.csv',admission)]:
        pd.DataFrame(rr).to_csv(out/fn,index=False,float_format='%.12g')
    check=dict(check);check.update({'grouped_metric_rows':len(stats),'grouped_cases':len(stats)//4,'ccus_metric_rows':len(rows),'ccus_cases':len(rows)//4,'GEM_admission':a,'CCUS_sources':source})
    (out/'R08_verification.json').write_text(json.dumps(dict(check),indent=2)+'\n')
    (out/'R08_app_data.json').write_text(json.dumps({'grouped':[x for x in stats if x['beta']==.1],'ccus':[x for x in rows if x['beta']==.1]},separators=(',',':'))+'\n')
    print(json.dumps(dict(check),indent=2));print(pd.DataFrame(stats).query("beta==0.1 and ((source=='EIA_dec24' and H==2027) or (source=='GEM_global' and H==2030))").to_string(index=False));print(pd.DataFrame(rows).query("beta==0.1 and H==2030").to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=P/'data');p.add_argument('--out',type=Path,default=P/'results');a=p.parse_args();main(a.data,a.out)
