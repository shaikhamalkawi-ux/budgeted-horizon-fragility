"""R03 exact decimal audit, integrated index, sharp coupling bounds, benchmark.
All real outputs are aggregates apart from a single index-addressed worked example
using previously supplied derived records. No raw identifiers or workbooks exported.
"""
from pathlib import Path
import sys,argparse,json,time,itertools,platform,math,hashlib
from fractions import Fraction
from decimal import Decimal
import numpy as np,pandas as pd
from scipy.optimize import milp,Bounds,LinearConstraint
import scipy
sys.path.insert(0,str(Path(__file__).resolve().parent/'toolkit'))
from bhf_toolkit import scaled_weights,curve,audit,classify,ihfi,inverse_area,critical,coupling_bounds,concentration
from run import extract,instance
OUT=Path(__file__).resolve().parent/'results'
H0={'CCUS capture':2030,'CCUS storage':2030,'Hydrogen':2027,'Grid queue':2030}
SRC={'CCUS capture':('expanded_pairwise_2025_2026.csv','IEA_est_capacity_2025'),
     'CCUS storage':('expanded_pairwise_2025_2026.csv','IEA_est_capacity_2025'),
     'Hydrogen':('H2_primary190.csv','baseline_capacity_mwel_2021'),
     'Grid queue':('LBNL_4464.csv','baseline_mw_2024')}

def brute(c,w,B):
    n=len(c); ans=[0]*(B+1)
    for bits in itertools.product((0,1),repeat=n):
        cost=sum(k*z for k,z in zip(c,bits)); val=sum(int(v)*z for v,z in zip(w,bits))
        if cost<=B:
            for b in range(cost,B+1): ans[b]=max(ans[b],val)
    return ans

def testing():
    rng=np.random.default_rng(4620360); checks=dict(synthetic_coupling_instances=0,all_permutations_checked=0,pointwise_bounds_checks=0,exact_area_identity_checks=0,independent_certificate_checks=0,scale_invariance_checks=0,benchmark_instances=0)
    bench=[]
    for k in range(35):
        n=int(rng.integers(2,7)); c=rng.integers(1,6,n).tolist()
        # Deliberate repeated capacity and high decimal precision.
        text=[str(Decimal(int(j))/Decimal(100)) for j in rng.integers(1,13,n)]
        if k%5==0:text[0]='0.12345678901234567890123456789'
        w,scale=scaled_weights(text); C=sum(map(int,w)); B=sum(c); a=curve(c,w,B); lo,hi=coupling_bounds(c,w,B)
        assert list(a)==brute(c,w,B)
        exact_lo=[C]*(B+1);exact_hi=[0]*(B+1)
        for perm in set(itertools.permutations(map(int,w))):
            env=brute(c,perm,B)
            exact_lo=[min(a,b) for a,b in zip(exact_lo,env)]
            exact_hi=[max(a,b) for a,b in zip(exact_hi,env)]
            checks['all_permutations_checked']+=1
        assert list(lo)==exact_lo and list(hi)==exact_hi
        checks['pointwise_bounds_checks']+=2*(B+1)
        for beta in [Fraction(1,20),Fraction(1,10),Fraction(1,5),Fraction(1,2),Fraction(1),Fraction(B,n)]:
            assert ihfi(a,C,n,beta)==inverse_area(a,C,n,beta)
            assert ihfi(lo,C,n,beta)<=ihfi(a,C,n,beta)<=ihfi(hi,C,n,beta)
            assert ihfi(curve(c,[int(v)*37 for v in w],B),C*37,n,beta)==ihfi(a,C,n,beta)
            checks['exact_area_identity_checks']+=1; checks['scale_invariance_checks']+=1
        Z=list(itertools.product((0,1),repeat=n)); vals=[sum(int(v)*z for v,z in zip(w,bits)) for bits in Z]; costs=[sum(v*z for v,z in zip(c,bits)) for bits in Z]
        for Btest in range(B+1):
            V,E,A=audit(c,w,Btest); f=[j for j,x in enumerate(costs) if x<=Btest]
            assert V==max(vals[j] for j in f)
            for i in range(n):
                assert E[i]==max(vals[j] for j in f if not Z[j][i])
                assert A[i]==max((vals[j] for j in f if Z[j][i]),default=None)
                checks['independent_certificate_checks']+=2
            if V:
                L=Fraction(19,20)*V; P,N=classify(V,E,A,L)
                S=[j for j in f if vals[j]>=L]
                assert P==[any(Z[j][i] for j in S) for i in range(n)]
                assert N==[all(Z[j][i] for j in S) for i in range(n)]
                checks['independent_certificate_checks']+=2*n
        checks['synthetic_coupling_instances']+=1
        if k<12:
            b=min(B,max(1,n//2)); V,E,A=audit(c,w,b)
            bench.append({'id':f'SYN{k+1:02d}','cost':c,'capacity_decimal':text,'capacity_scale':scale,'budget':b,'exact_envelope_scaled':list(map(int,a)),'conditional_values_scaled':{'V':V,'E':E,'A':A},'IHFI_beta_half':str(ihfi(a,C,n,Fraction(1,2))), 'coupling_lower_scaled':list(map(int,lo)), 'coupling_upper_scaled':list(map(int,hi))})
    checks['benchmark_instances']=len(bench)
    (OUT/'synthetic_benchmark.json').write_text(json.dumps(bench,indent=2)+'\n')
    return checks

def main(data):
    counts=testing(); ds=extract(data); raw={}
    for view,(fn,col) in SRC.items():raw[view]=pd.read_csv(next(data.rglob(fn)),dtype=str)[col]
    old=pd.read_csv(OUT/'witness_audit.csv')
    sweeps=[]; agg=[]; timing=[]; example=None; shifts=[]
    for view,d in ds.items():
        for H in range(H0[view]-2,H0[view]+3):
            _,x,c,w_float,old_a,*_=instance(d,H); w,scale=scaled_weights(raw[view].loc[x.index].tolist()); C=sum(map(int,w)); n=len(w)
            K=max(sum(c),int(Fraction(1,5)*n)); a=curve(c,w,K); v=np.asarray(a,dtype=float)/scale
            assert np.allclose(v,old_a,rtol=1e-10,atol=1e-6)
            costs=c.tolist(); lo,hi=coupling_bounds(costs,w,int(Fraction(1,2)*n))
            expect=concentration(w); row={'view':view,'H':H,'n':n,'source_decimal_scale':scale,'capacity':str(Fraction(C,scale)),'HHI':expect['HHI'],'Gini':expect['Gini'],'top10_share':expect['top10_share'],'near_H_capacity_share':sum(int(ww) for kk,ww in zip(c,w) if kk==1)/C,'cost1_record_share':float(np.mean(c==1))}
            for q in ['0.1','0.2','0.5']:
                b=critical(a,C,q); row['B_'+q]=b; row['NFT_'+q]=b/n
            for beta in [Fraction(1,20),Fraction(1,10),Fraction(1,5),Fraction(1,2)]:
                actual=ihfi(a,C,n,beta); lower=ihfi(lo,C,n,beta); upper=ihfi(hi,C,n,beta)
                assert actual==inverse_area(a,C,n,beta) and lower<=actual<=upper
                bstr=str(float(beta)); row['IHFI_'+bstr]=float(actual);row['coupling_min_'+bstr]=float(lower);row['coupling_max_'+bstr]=float(upper)
            agg.append(row)
            for beta in [Fraction(1,20),Fraction(1,10),Fraction(1,5)]:
                B=int(beta*n); V,E,A=audit(costs,w,B); assert int(a[B])==V
                P,N=classify(V,E,A,Fraction(19,20)*V) if V else ([False]*n,[False]*n)
                D=[V-e for e in E]; maxd=max(D); j=D.index(maxd)
                rr={'view':view,'H':H,'beta':float(beta),'B':B,'n':n,'V_pct':100*float(Fraction(V,C)),'possible95':sum(P) if V else None,'necessary95':sum(N) if V else None,'best_REL_pp':100*float(Fraction(maxd,C)),'max_REL_ties':sum(val==maxd for val in D),'top_row_ordinal_1based':int(x.index[j])+1}
                sweeps.append(rr)
                if beta==Fraction(1,10):
                    pre=old[(old.view==view)&(old.horizon==H)].iloc[0]
                    assert abs(rr['V_pct']-pre.V_pct)<1e-8 and abs(rr['best_REL_pp']-pre.best_exclusion_pp)<1e-8
                    shifts.append({'view':view,'H':H,'exact_possible95':sum(P),'R02_possible95':int(pre['possible_0.95']),'exact_necessary95':sum(N),'R02_necessary95':int(pre['necessary_0.95'])})
                if beta==Fraction(1,10) and H==H0[view]:
                    # Runtime: same DP for one unconstrained maximum versus MILP;
                    # separate all-record audit; medians three runs, invariant check.
                    times={k:[] for k in ['curve_single_s','milp_single_s','audit_all_s']}
                    result=None
                    for rep in range(3):
                        t=time.perf_counter(); vv=curve(costs,w,B)[-1];times['curve_single_s'].append(time.perf_counter()-t)
                        t=time.perf_counter(); r=milp(-w_float,integrality=np.ones(n),bounds=Bounds(0,1),constraints=LinearConstraint(c,0,B),options={'mip_rel_gap':1e-10,'time_limit':60});times['milp_single_s'].append(time.perf_counter()-t)
                        assert r.success and np.isclose(int(vv)/scale,-r.fun,rtol=1e-9,atol=1e-6)
                        t=time.perf_counter(); aa=audit(costs,w,B);times['audit_all_s'].append(time.perf_counter()-t)
                        assert aa==(V,E,A)
                    timing.append({'view':view,'n':n,'B':B,'dtype':str(w.dtype),'array_storage_bytes_lower_bound':2*(n+1)*(B+1)*8,**{k:float(np.median(v)) for k,v in times.items()}})
                    if view=='Hydrogen':
                        example={'view':view,'horizon':H,'source_file':SRC[view][0],'source_data_row_1based':int(x.index[j])+1,'weight_mwel_exact':str(Fraction(int(w[j]),scale)),'baseline_year':int(x.iloc[j].a),'crossing_cost':int(c[j]),'B':B,'severity':'0.95','possible':P[j],'necessary':N[j],'V_pct':rr['V_pct'],'excluded_pct':100*float(Fraction(E[j],C)),'REL_pp':rr['best_REL_pp'],'weight_baseline_fraction':str(Fraction(int(w[j]),C))}
    pd.DataFrame(sweeps).to_csv(OUT/'R03_budget_sweep.csv',index=False)
    pd.DataFrame(agg).to_csv(OUT/'R03_integrated_fragility.csv',index=False)
    pd.DataFrame(shifts).to_csv(OUT/'R03_exact_vs_R02_membership.csv',index=False)
    pd.DataFrame(timing).to_csv(OUT/'R03_runtime.csv',index=False)
    (OUT/'R03_worked_example.json').write_text(json.dumps(example,indent=2)+'\n')
    counts.update({'real_view_horizon_cases':len(agg),'real_budget_cases':len(sweeps),'real_area_identity_checks':4*len(agg),'runtime_MILP_agreements':3*len(timing),'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'machine':platform.machine(),'processor':platform.processor(),'timing_scope':'median 3 runs; one unconstrained DP vs one MILP, all-record audit separately; arrays only memory lower bound; timings hardware-dependent'})
    (OUT/'R03_verification.json').write_text(json.dumps(counts,indent=2)+'\n')
    print(pd.DataFrame(agg).query('H==2030 or (view=="Hydrogen" and H==2027)')[['view','H','n','HHI','Gini','top10_share','cost1_record_share','IHFI_0.1','coupling_min_0.1','coupling_max_0.1','IHFI_0.2','coupling_min_0.2','coupling_max_0.2']].to_string(index=False))
    print(pd.DataFrame(sweeps).query('(H==2030 or (view=="Hydrogen" and H==2027))').to_string(index=False));print(example);print(timing);print(counts)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True,type=Path);main(p.parse_args().data)
