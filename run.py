"""New experiments: budgeted reported-schedule revision envelopes.
Usage: python run.py --data /path/to/extracted/Gases_Supplementary_Data.zip
Exact frozen study inputs are distributed separately under source-specific data terms.
"""
from pathlib import Path
import argparse, itertools, json, hashlib, math
import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
out=P/'results'; figs=P/'figures'; out.mkdir(exist_ok=True); figs.mkdir(exist_ok=True)
def dp(c,w):
    a=np.zeros(int(sum(c))+1)
    for ci,wi in zip(c,w):
        a[ci:]=np.maximum(a[ci:],a[:-ci]+wi)
    assert np.all(np.diff(a)>=-1e-8) and np.isclose(a[-1],sum(w))
    return a
def greedy(c,w,B,criterion='ratio',fractional=False):
    s=w/c if criterion=='ratio' else w if criterion=='weight' else -c
    val=0.; left=B
    for i in np.argsort(-s,kind='stable'):
        if c[i]<=left: val+=w[i];left-=c[i]
        elif fractional: val+=left/c[i]*w[i];break
    return val
def critical(a,w,q):
    return int(np.searchsorted(a,q*sum(w)-1e-8))
FROZEN_SHA256={
 'expanded_pairwise_2025_2026.csv':'2301cc52fdd2e90f25e2bfdc4e74afdf96401e02788eff8429e360ed49993f60',
 'H2_primary190.csv':'db8033bad305eaedacf6e7a5a8db8064071df3d6be71ac212527f1c3f2b6efbb',
 'LBNL_4464.csv':'16c912b60b8f4c82f8d2588a363f1b6dc09398edc7ec3af4b7aafd8b8889582b'}
def frozen_files(data):
    f={}
    for name,h in FROZEN_SHA256.items():
        paths=list(data.rglob(name))
        if len(paths)!=1: raise ValueError(f'Expected exactly one {name}; found {len(paths)}')
        if hashlib.sha256(paths[0].read_bytes()).hexdigest()!=h: raise ValueError(f'SHA-256 mismatch: {name}')
        f[name]=paths[0]
    return f

def extract(data):
    f=frozen_files(data)
    (out/'input_sha256.json').write_text(json.dumps({k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in f.items()},indent=2))
    x=pd.read_csv(f['expanded_pairwise_2025_2026.csv']); assert len(x)==461 and x.ID.is_unique
    def pack(d,ys,w,pre=None):
        t=d[ys+[w]].copy(); t.columns=['a','b','w']
        t['p']=np.nan if pre is None else d[pre]
        for col in ['a','b','p','w']: t[col]=pd.to_numeric(t[col],errors='coerce')
        for col in ['a','b','p']:
            v=t[col].dropna().to_numpy()
            if not np.all(np.isfinite(v)) or np.any(v!=np.floor(v)): raise ValueError('Noninteger or nonfinite reported year')
        return t
    d={}
    for name,types in [('CCUS capture',['capture','full chain','ccu']),('CCUS storage',['storage','t&s','full chain'])]:
        sub=x[x.Project_type_2025.str.lower().isin(types)]
        d[name]=pack(sub,['Operation_2025','Operation_2026'],'IEA_est_capacity_2025')
    h=pd.read_csv(f['H2_primary190.csv']); assert len(h)==190 and h.reference.is_unique
    d['Hydrogen']=pack(h,['online_2022','online_2023'],'baseline_capacity_mwel_2021','online_2021')
    g=pd.read_csv(f['LBNL_4464.csv']); assert len(g)==4464 and g.key.is_unique
    for s in [2024,2025,2026]: g[f'y{s}']=pd.to_datetime(g[f'prop_date_{s}'],errors='coerce').dt.year
    d['Grid queue']=pack(g,['y2025','y2026'],'baseline_mw_2024','y2024')
    return d
def instance(d,H):
    elig=d[(d.w>0)&np.isfinite(d.a)&np.isfinite(d.b)&np.isfinite(d.w)].copy()
    x=elig[elig.a<=H].copy(); c=(H-x.a+1).to_numpy(dtype=int); w=x.w.to_numpy()
    assert (c>=1).all() and len(c)>0 and (w>0).all()
    a=dp(c,w); lost=x.b>H
    D=int((x.b-x.a).clip(lower=0).sum()); cross=int(c[lost].sum())
    gross=float(x.loc[lost,'w'].sum()); gains=float(elig.loc[(elig.a>H)&(elig.b<=H),'w'].sum())
    assert cross<=D and gross<=a[min(D,len(a)-1)]+1e-6 and gross<=a[min(cross,len(a)-1)]+1e-6
    return elig,x,c,w,a,D,cross,gross,gains
def main(data):
    ds=extract(data); H0={'CCUS capture':2030,'CCUS storage':2030,'Hydrogen':2027,'Grid queue':2030}
    allr=[]; anchors=[]; calibr=[]; curves=[]; tests=[]; checks=0; mi=0
    for name,d in ds.items():
        for H in range(H0[name]-2,H0[name]+3):
            elig,x,c,w,a,D,cross,gross,gains=instance(d,H); n=len(c); S=float(w.sum())
            row={'view':name,'horizon':H,'scope_rows':len(d),'valid_rows':len(elig),'n':n,'capacity':S,'total_slack':int(sum(c)),'gross_loss_pct':100*gross/S,'gain_pct':100*gains/S,'net_change_pct':100*(gains-gross)/S,'observed_B':D,'observed_cross_B':cross,'observed_cross_n':int((x.b>H).sum()),'bound_at_observed_B_pct':100*a[min(D,len(a)-1)]/S,'B10':critical(a,w,.10),'B20':critical(a,w,.20),'B50':critical(a,w,.50)}
            for rate in [.05,.1,.25,.5,1.]:
                B=int(np.floor(rate*n)); opt=float(a[min(B,len(a)-1)])
                gr=greedy(c,w,B); cap=greedy(c,w,B,'weight'); near=greedy(c,w,B,'near'); ub=greedy(c,w,B,fractional=True)
                uni=float(w[c<=B//n].sum())
                assert max(gr,cap,near,uni)<=opt+1e-6 and opt<=ub+1e-6 and ub-max(gr,0)<=w.max()+1e-6
                row[f'exact_{rate}']=100*opt/S
                row[f'ratio_{rate}']=100*gr/S
                row[f'capacity_{rate}']=100*cap/S
                row[f'near_{rate}']=100*near/S
                row[f'fractional_{rate}']=100*ub/S
                row[f'uniform_{rate}']=100*uni/S
                checks+=1
            allr.append(row)
            if H==H0[name]:
                anchors.append(row)
                for Bcurve in range(n+1):
                    curves.append({'view':name,'rate':Bcurve/n,'loss_pct':100*a[min(Bcurve,len(a)-1)]/S})
                # independently verify forward and inverse integer program
                for rate in [.05,.1,.25]:
                    B=int(np.floor(rate*n))
                    res=milp(-w,integrality=np.ones(n),bounds=Bounds(0,1),constraints=LinearConstraint(c,0,B),options={'mip_rel_gap':1e-10,'time_limit':20})
                    assert res.success and np.isclose(-res.fun,a[B],rtol=1e-8,atol=1e-6),(name,rate,res.message)
                    mi+=1
                for q in [.10,.20,.50]:
                    B=critical(a,w,q)
                    # Test threshold exactly and minimality using DP.
                    assert a[B]>=q*S-1e-6 and (B==0 or a[B-1]<q*S-1e-8)
                    mi+=1
            # Chronological calibration on prior transition, same H; selection is retrospective.
            if elig.p.notna().all():
                prior=elig[elig.p<=H]
                if len(prior):
                    priorD=float((prior.a-prior.p).clip(lower=0).sum())
                    B=int(math.ceil(priorD/len(prior)*n)); L=float(a[min(B,len(a)-1)])
                    calibr.append({'view':name,'horizon':H,'prior_n':len(prior),'prior_positive_years':priorD,'test_n':n,'budget':B,'realized_positive_years':D,'observed_gross_pct':100*gross/S,'bound_pct':100*L/S,'budget_contains_observed_vector':D<=B,'observed_crossing_cost_within_budget':cross<=B,'observed_loss_below_bound':gross<=L+1e-6})
    # Cap on positive shift of an individual record (zero shift always allowed).
    caprows=[]
    for name,d in ds.items():
        H=H0[name]; _,x,c,w,a,D,cross,gross,gains=instance(d,H); S=sum(w); B=int(.1*len(c))
        for cap in [1,2,3,5,1000]:
            m=c<=cap; v=dp(c[m],w[m]) if m.any() else np.zeros(1)
            b20=critical(v,w,.2) if v[-1]>=.2*S-1e-8 else None
            caprows.append({'view':name,'horizon':H,'max_record_shift':cap,'eligible_crossers':int(m.sum()),'max_possible_loss_pct':100*v[-1]/S,'loss_at_B01_pct':100*v[min(B,len(v)-1)]/S,'B20':b20})
    pd.DataFrame(caprows).to_csv(out/'individual_cap_sensitivity.csv',index=False)
    # Joint target crossing: each Full chain record has one shift, never two.
    source=pd.read_csv(next(data.rglob('expanded_pairwise_2025_2026.csv')))
    typ=source.Project_type_2025.str.lower()
    m=typ.isin(['capture','ccu','full chain','storage','t&s']) & (source.Operation_2025<=2030) & (source.IEA_est_capacity_2025>0)
    x=source[m]; t=typ[m]; c=(2031-x.Operation_2025).to_numpy(dtype=int)
    w=x.IEA_est_capacity_2025.to_numpy(); wc=w*t.isin(['capture','ccu','full chain']).to_numpy(); ws=w*t.isin(['storage','t&s','full chain']).to_numpy()
    S1=wc.sum(); S2=ws.sum(); assert len(x)==len(c)
    jrows=[]
    for q in [.05,.1,.2,.3,.5]:
        b1=critical(dp(c[wc>0],wc[wc>0]),wc[wc>0],q); b2=critical(dp(c[ws>0],ws[ws>0]),ws[ws>0],q)
        res=milp(c.astype(float),integrality=np.ones(len(c)),bounds=Bounds(0,1),constraints=LinearConstraint(np.vstack([wc,ws]),[q*S1,q*S2],[np.inf,np.inf]),options={'mip_rel_gap':0,'time_limit':60})
        assert res.success,res.message
        z=np.rint(res.x).astype(int); B=int(c@z); assert abs(B-res.fun)<1e-6 and wc@z>=q*S1-1e-6 and ws@z>=q*S2-1e-6 and max(b1,b2)<=B<=b1+b2
        # A solver dual bound equal to the integer primal certifies optimality up to solver tolerance.
        assert abs(float(res.mip_dual_bound)-B)<1e-6
        jrows.append({'target_loss_pct':100*q,'capture_only_B':b1,'storage_only_B':b2,'joint_B':B,'sum_separate_B':b1+b2,'joint_savings':b1+b2-B,'selected_records':int(z.sum()),'selected_full_chain':int((z*(t=='full chain').to_numpy()).sum()),'witness_capture_pct':100*(wc@z)/S1,'witness_storage_pct':100*(ws@z)/S2,'dual_bound':float(res.mip_dual_bound)})
    pd.DataFrame(jrows).to_csv(out/'joint_thresholds.csv',index=False)
    print(pd.DataFrame(jrows).to_string(index=False))
    # Random tiny synthetic cases independent exhaustive enumeration.
    rng=np.random.default_rng(4620358)
    for ntest in range(150):
        n=int(rng.integers(1,11)); c=rng.integers(1,12,n); w=rng.integers(1,120,n).astype(float)
        a=dp(c,w); brute=np.zeros(len(a))
        for bits in itertools.product([0,1],repeat=n):
            z=np.asarray(bits); b=int(z@c); brute[b:]=np.maximum(brute[b:],z@w)
        assert np.array_equal(a,brute)
        tests.append({'n':n,'budgets':len(a)})
    pd.DataFrame(allr).to_csv(out/'horizon_sensitivity.csv',index=False)
    pd.DataFrame(anchors).to_csv(out/'anchor_results.csv',index=False)
    pd.DataFrame(calibr).to_csv(out/'chronological_budget_transfer.csv',index=False)
    pd.DataFrame(curves).to_csv(out/'envelope_curves.csv',index=False)
    (out/'verification.json').write_text(json.dumps({'synthetic_cases':len(tests),'synthetic_budget_checks':sum(t['budgets'] for t in tests),'anchor_milp_agreements':12,'anchor_inverse_threshold_checks':12,'joint_milp_certificates':5,'view_horizon_budget_checks':checks,'random_seed':4620358,'scope_note':'floating-point source capacities; exact integer combinatorics with tolerance'},indent=2))
    plt.rcParams.update({'font.size':8,'axes.labelsize':8,'legend.fontsize':7,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
    colors=['#005B91','#BB4A19','#007C60','#6746A4']; styles=['-','--','-.',':']
    fig,ax=plt.subplots(figsize=(3.45,2.35),layout='constrained')
    for (name,sub),co,ls in zip(pd.DataFrame(curves).groupby('view',sort=False),colors,styles):
        ax.step(sub.rate,sub.loss_pct,where='post',label=name,color=co,linestyle=ls,lw=1.5)
    ax.set(xlabel='Revision budget per eligible record (years)',ylabel='Worst gross capacity loss (%)',xlim=(0,1),ylim=(0,100))
    ax.grid(alpha=.22);ax.legend(loc='lower right');fig.savefig(figs/'envelopes.pdf');plt.close(fig)
    fig,ax=plt.subplots(figsize=(3.45,2.3),layout='constrained')
    for (name,sub),co,ls in zip(pd.DataFrame(allr).groupby('view',sort=False),colors,styles):
        ax.plot(sub.horizon-H0[name],sub.B20/sub.n,label=name,color=co,linestyle=ls,lw=1.5,marker='o',ms=3)
    ax.set(xlabel='Horizon offset from anchor (years)',ylabel='Critical 20% budget / eligible record',xticks=range(-2,3)); ax.grid(alpha=.22); ax.legend();fig.savefig(figs/'thresholds.pdf');plt.close(fig)
    print(pd.DataFrame(anchors)[['view','n','valid_rows','horizon','capacity','B10','B20','B50','gross_loss_pct','observed_B','observed_cross_B','bound_at_observed_B_pct','exact_0.1','ratio_0.1','capacity_0.1','near_0.1','fractional_0.1']].to_string(index=False))
    print(pd.DataFrame(calibr).to_string(index=False));print((out/'verification.json').read_text())
if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('--data',required=True,type=Path); main(p.parse_args().data)
