"""R10 empirical extension. Run at R10 root: python release/code/run_r10.py.
Requires input/ and work/{r09,intake}; package provenance describes acquisition.
No raw or linked individual data published. All target definitions in PROTOCOL_R10.
"""
from pathlib import Path
import io,json,zipfile,math,hashlib,re, warnings
import numpy as np,pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score,average_precision_score,brier_score_loss
warnings.filterwarnings('ignore',category=UserWarning)
ROOT=Path(__file__).resolve().parents[2]; I=ROOT/'input'; W=ROOT/'work'; R=W/'r09'; T=W/'intake'; OUT=ROOT/'release'/'results'; PRI=ROOT/'release'/'private'
OUT.mkdir(parents=True,exist_ok=True); PRI.mkdir(parents=True,exist_ok=True)
def csv(d,name,private=False):
    d.to_csv((PRI if private else OUT)/name,index=False,float_format='%.10g')
def js(o,name):
    (OUT/name).write_text(json.dumps(o,indent=2,default=str))
def read(p,**kwargs):
    return pd.read_csv(p,dtype=kwargs.pop('dtype',str),keep_default_na=False,**kwargs)
def date(s): return pd.to_datetime(s,format='mixed',errors='coerce')
def num(s): return pd.to_numeric(s,errors='coerce')
def rankmask(score,k,keys):
    order=sorted(range(len(score)),key=lambda i:(-float(score[i]),keys[i]))
    mask=np.zeros(len(score),bool);mask[order[:k]]=True;return mask
def bounds(w,l,a,b):
    c=w*(a.astype(int)-b.astype(int));un=l=='?';d=float(c[l=='D'].sum());return d,float(d+np.minimum(c[un],0).sum()),float(d+np.maximum(c[un],0).sum())
def summarize(w,l,a):
    return float(w[a&(l=='D')].sum()),float(w[a&(l=='D')].sum()+w[a&(l=='?')].sum())
def audit(w,l,a,b,rng,evidence=None):
    c=np.abs(w*(a.astype(int)-b.astype(int))); u=np.flatnonzero(l=='?'); q=math.ceil(.25*len(u)); width=float(c[u].sum())
    best=sorted(u,key=lambda i:(-c[i],i))[:q]; size=sorted(u,key=lambda i:(-w[i],i))[:q]
    rand=float(np.mean([c[rng.choice(u,q,replace=False)].sum() for _ in range(200)])) if q else 0.
    return dict(unknown_n=len(u),Q=q,width_MW=width,best_reduction_MW=float(c[best].sum()),size_reduction_MW=float(c[size].sum()),random_mean_reduction_MW=rand,info_available_best=int(np.sum(evidence[best])) if evidence is not None else None,info_available_size=int(np.sum(evidence[size])) if evidence is not None else None)
def key(row): return (str(row.plant_id),str(row.generator_id),str(row.state))
r=read(R/'private_followup/R09_followup_records.csv');r=r[r.primary_march=='1'].copy()
for c in ['baseline_year','horizon_months','endpoint_year','planned_year','planned_month','crossing_months','capacity_MW']: r[c]=num(r[c])
rank=read(R/'private_followup/R09_private_rankings.csv').rename(columns={'baseline':'baseline_year','horizon':'horizon_months'})
for c in ['baseline_year','horizon_months']:rank[c]=num(rank[c])
r=r.merge(rank,on=['baseline_year','horizon_months','plant_id','generator_id'],validate='one_to_one')
r['key']=[key(x) for x in r.itertuples()];r['pidnum']=r.plant_id.astype(int)
r=r.sort_values(['baseline_year','horizon_months','pidnum','generator_id']).reset_index(drop=True)
assert len(r)==9061 and (r.outcome=='?').sum()==446
# EIA923: parse generator-level records exactly, not plant-level proxy
PM={'Solar Photovoltaic':{'PV'},'Batteries':{'BA'},'Onshore Wind Turbine':{'WT'},'Offshore Wind Turbine':{'WT'},
'Natural Gas Fired Combustion Turbine':{'GT','CT'},'Natural Gas Fired Combined Cycle':{'CT','CA','CS'},
'Natural Gas Internal Combustion Engine':{'IC'},'Conventional Hydroelectric':{'HY'},'Natural Gas Steam Turbine':{'ST'},
'Nuclear':{'ST'},'Geothermal':{'ST','BT'},'Conventional Steam Coal':{'ST'},'Solar Thermal without Energy Storage':{'ST'},
'Landfill Gas':{'IC','GT','ST'},'Wood/Wood Waste Biomass':{'ST','IC'},'Petroleum Liquids':{'IC','GT','ST'},'Other Waste Biomass':{'ST','IC'}}
target=set(r.key); gen_audit=[]; observations=[]
months='January February March April May June July August September October November December'.split()
for y in range(2019,2026):
    z=zipfile.ZipFile(I/f'f923_{y}.zip'); file=next(n for n in z.namelist() if '2_3_4_5' in n and n.lower().endswith('.xlsx'))
    w=pd.ExcelFile(io.BytesIO(z.read(file))); sheet=next(s for s in w.sheet_names if 'generator data' in s.lower())
    d=pd.read_excel(w,sheet,header=5,dtype=str,keep_default_na=False)
    d.columns=[' '.join(str(c).split()) for c in d.columns];d['key']=list(zip(d['Plant Id'].str.strip(),d['Generator Id'].str.strip(),d['Plant State'].str.strip()))
    g=d[d.key.isin(target)].copy();duplicate=g.key.duplicated(keep=False); clean=g[~duplicate]
    gen_audit.append(dict(year=y,rows=len(d),candidate_rows=len(g),duplicate_rows=int(duplicate.sum()),unique_keys=len(clean)))
    for x in clean.to_dict('records'):
       vals=[pd.to_numeric(x.get('Net Generation '+m,''),errors='coerce') for m in months]
       pos=[m+1 for m,v in enumerate(vals) if pd.notna(v) and v>0]
       observations.append(dict(key=x['key'],year=y,pm=x['Reported Prime Mover'],positive_months=pos,reported_months=sum(pd.notna(v) for v in vals)))
    print('923',y,len(d),len(clean),flush=True)
obs={}
for x in observations:obs.setdefault(x['key'],[]).append(x)
csv(pd.DataFrame(gen_audit),'R10_EIA923_intake.csv')
# Full mapping and native exact-match admission
x=read(I/'crosswalk.csv');x['E']=list(zip(x.EIA_PLANT_ID,x.EIA_GENERATOR_ID,x.EIA_STATE));x['C']=list(zip(x.CAMD_PLANT_ID,x.CAMD_UNIT_ID,x.CAMD_STATE))
x=x[(x.EIA_PLANT_ID!='') & (x.EIA_GENERATOR_ID!='') & (x.CAMD_PLANT_ID!='') & (x.CAMD_UNIT_ID!='')].copy()
emap=x.groupby('E').C.nunique();cmap=x.groupby('C').E.nunique()
xc=x[x.E.isin(target)].copy()
xc['strict']=[(emap[a]==1 and cmap[b]==1 and a[0]==b[0] and a[2]==b[2] and 'Step 1a: Exact match' in mt and (a[1]==b[1] or a[1]==cg) and flag=='0') for a,b,mt,cg,flag in zip(xc.E,xc.C,xc.MATCH_TYPE_GEN,xc.CAMD_GENERATOR_ID,xc.PLANT_ID_CHANGE_FLAG)]
strict={k:g.iloc[0] for k,g in xc[xc.strict].groupby('E') if g.C.nunique()==1 and g.EIA_UNIT_TYPE.nunique()==1 and g.CAMD_FUEL_TYPE.nunique()==1}
epa=read(T/'R10_EPA_candidate_daily_rows.csv.gz');epa['C']=list(zip(epa.CAMD_PLANT_ID,epa.CAMD_UNIT_ID,epa.State));epa['dt']=date(epa.Date);epa['positive']=(num(epa['Sum of the Operating Time'])>0)&(num(epa['Gross Load (MWh)'])>0)
epaobs={k:g for k,g in epa.groupby('C')}
epacheck=[]; raw_strict=[]
# Independent raw read for strict candidate CAMD units: direct gzip member (date+both>0)
import gzip,csv as csvmod
strict_c=set(v.C for v in strict.values())
# Original intake deliberately filtered candidate keys by their baseline-to-end years;
# compare that identical subset, while retaining newly read strict-key rows for earlier/later evidence.
cand=read(T/'catalyst_r09_candidates.csv')
active_year={}
for rr in cand.itertuples():
    k=(rr.CAMD_PLANT_ID,rr.CAMD_UNIT_ID,rr.CAMD_STATE)
    for y in range(int(rr.baseline_year),int(rr.endpoint_year)+1):active_year.setdefault(y,set()).add(k)
# Candidate intake files have been hashed; cross-check positive counts for strict matched CAMD via raw selected states only.
for archive in ['epa2018_21.zip','epa2022_25.zip']:
 z=zipfile.ZipFile(I/archive)
 for fname in z.namelist():
    mat=re.fullmatch(r'emissions-daily-(\d{4})-([a-z]{2})\.csv\.gz',fname)
    if not mat: continue
    state=mat[2].upper()
    if not any(k[2]==state for k in strict_c):continue
    with z.open(fname) as member,gzip.open(member,'rt',encoding='utf-8-sig',newline='') as f:
        rd=csvmod.DictReader(f)
        # only strict keys with matching native state; column names documented in frozen extract
        cnt=0; full=0
        for q in rd:
            c=(str(q['Facility ID']).strip(),str(q['Unit ID']).strip(),str(q['State']).strip())
            if c not in strict_c:continue
            try: positive=float(q['Sum of the Operating Time'])>0 and float(q['Gross Load (MWh)'])>0
            except (ValueError,TypeError):positive=False
            full+=int(positive)
            cnt+=int(positive and c in active_year.get(int(mat[1]),set()))
            raw_strict.append(dict(C=c,dt=q['Date'],positive=positive))
    frozen=int(epa[epa.file.eq(fname[:-3]) & epa.C.isin(strict_c)].positive.sum())
    assert cnt==frozen,(fname,cnt,frozen)
    epacheck.append(dict(file=fname,positive_in_prior_window=cnt,positive_all_available_strict=full))
csv(pd.DataFrame(epacheck),'R10_EPA_raw_check.csv')
raw_df=pd.DataFrame(raw_strict);raw_df['dt']=date(raw_df.dt)
epaobs={k:g for k,g in raw_df.groupby('C')}
print('EPA strict crosswalk',len(strict),'raw checks',len(epacheck),flush=True)
def activity(row):
    begin=row.baseline_year;end=row.endpoint_year
    z=obs.get(row.key,[])
    compatible=[x for x in z if x['pm'] in PM.get(row.technology,set())]
    gen_bef=sum(bool(x['positive_months']) for x in compatible if x['year']<=begin)>0
    gen_with=[(x['year'],m) for x in compatible if begin<x['year']<=end for m in x['positive_months']]
    gen_after=[(x['year'],m) for x in compatible if x['year']>end for m in x['positive_months']]
    gen_cov=any(begin<x['year']<=end and x['reported_months']>0 for x in compatible)
    c=strict.get(row.key)
    eligible=c is not None and c.EIA_UNIT_TYPE in PM.get(row.technology,set()) and 'Gas' in c.CAMD_FUEL_TYPE and 'Natural Gas' in row.technology
    dg=epaobs.get(c.C) if eligible else None
    if dg is not None:
        dt=dg.loc[dg.positive,'dt'];before=(dt.dt.year<=begin).any();within=dt[(dt.dt.year>begin)&(dt.dt.year<=end)];after=dt[dt.dt.year>end]
        epacov=bool(((dg.dt.dt.year>begin)&(dg.dt.dt.year<=end)).any())
    else:before=False;within=pd.Series([],dtype='datetime64[ns]');after=within;epacov=False
    return dict(gen_candidate=bool(z),gen_cov=gen_cov,gen_before=gen_bef,gen_within=bool(gen_with),gen_after=bool(gen_after),
        gen_first_in=str(min(gen_with)) if gen_with else '',epa_candidate=row.key in setxc,epa_strict=eligible,epa_cov=epacov,epa_before=bool(before),epa_within=not within.empty,epa_after=not after.empty,epa_first_in=str(within.min().date()) if not within.empty else '')
setxc=set(xc.E);act=pd.DataFrame([activity(row) for row in r.itertuples()]);r=pd.concat([r,act],axis=1);r['union_activity']=r.gen_within|r.epa_within
csv(r[['baseline_year','horizon_months','plant_id','generator_id','state','technology','outcome','reason','capacity_MW']+list(act.columns)+['union_activity']],'R10_activity_linkage_PRIVATE.csv',True)
summary=[]
for (y,h,label),g in r.groupby(['baseline_year','horizon_months','outcome']):
    d=dict(baseline=y,horizon=h,outcome=label,n=len(g),capacity_MW=g.capacity_MW.sum())
    for c in act.columns:
      if g[c].dtype==bool:d[c+'_n']=int(g[c].sum());d[c+'_MW']=float(g.loc[g[c],'capacity_MW'].sum())
    d['union_activity_n']=int(g.union_activity.sum());d['union_activity_MW']=float(g.loc[g.union_activity,'capacity_MW'].sum());summary.append(d)
csv(pd.DataFrame(summary),'R10_activity_summary.csv')
print('activity summary',r.groupby('outcome')[['gen_cov','gen_within','epa_strict','epa_cov','epa_within','union_activity']].sum().to_dict(),flush=True)
# Temporal models and paired exact contrast on frozen R09 data, no proxy leakage
r['logmw']=np.log1p(r.capacity_MW); r['stage']=r.baseline_status.str.extract(r'\(([^)]+)\)',expand=False).fillna('unknown')
manifest=json.load(open(R/'data/source_followup/R09_source_manifest.json'));available={a['year']:pd.Timestamp(a['member_timestamp']) for a in manifest if a['type']=='annual'}
mrows=[]; contrasts=[]; audits=[]; train_audit=[]; predrows=[];boot=[];rng=np.random.default_rng(13110)
BASE=['size','proximity','ratio']; OLD=['BHF_ind','IHFI_ind','BHF_group','IHFI_group'];features=['stage','technology','logmw','crossing_months']
def model(train,g,which):
    cols=ColumnTransformer([('cat',OneHotEncoder(handle_unknown='ignore'),['stage','technology']),('num',StandardScaler(),['logmw','crossing_months'])])
    est=LogisticRegression(C=1,max_iter=1000,random_state=13110) if which=='logistic' else RandomForestClassifier(n_estimators=200,min_samples_leaf=15,max_features='sqrt',random_state=13110,n_jobs=2)
    pipe=make_pipeline(cols,est);pipe.fit(train[features],train.outcome.eq('D'));return pipe.predict_proba(g[features])[:,1]
def stage_prob(t,g):
    p=t.outcome.eq('D').mean(); st=t.groupby('stage').outcome.agg(n='size',d=lambda s:s.eq('D').sum())
    return np.array([(st.loc[v,'d']+10*p)/(st.loc[v,'n']+10) if v in st.index else p for v in g.stage])
for (y,h),g in r.groupby(['baseline_year','horizon_months'],sort=True):
    g=g.reset_index(drop=True);n=len(g);K=math.ceil(n*.1);w=g.capacity_MW.to_numpy();l=g.outcome.to_numpy();keylist=list(zip(g.pidnum,g.generator_id))
    past=r[(r.horizon_months==h)&(r.endpoint_year<y)].copy()
    past=past[past.endpoint_year.map(available).le(pd.Timestamp(f'{y}-12-31'))]
    tr=past[past.outcome!='?']; masks={p:num(g[p+'_rank']).to_numpy()<=K for p in BASE+OLD}
    is_mature=len(tr)>0 and tr.outcome.nunique()==2
    train_audit.append(dict(baseline=y,horizon=h,n=n,K=K,mature=is_mature,train_known=len(tr),train_years=';'.join(map(str,sorted(tr.baseline_year.unique()))),train_max_endpoint=int(tr.endpoint_year.max()) if len(tr) else '',train_max_member_date=str(max(tr.endpoint_year.map(available)).date()) if len(tr) else '',train_distinct_plant=tr.plant_id.nunique()))
    if not is_mature: continue
    # select strongest simple policy using earlier available cohorts, normalized capture
    perf={p:[] for p in BASE}
    for _,v in past.groupby('baseline_year'):
      kk=math.ceil(len(v)*.1)
      for p in BASE:perf[p].append(v.loc[(num(v[p+'_rank'])<=kk)&v.outcome.eq('D'),'capacity_MW'].sum()/v.capacity_MW.sum())
    prior=max(BASE,key=lambda p:(np.mean(perf[p]),-BASE.index(p)))
    probs={'stage':stage_prob(tr,g),'logistic':model(tr,g,'logistic'),'RF':model(tr,g,'RF')}
    tdis=tr[~tr.plant_id.isin(g.plant_id)]
    if tdis.outcome.nunique()==2:probs['logistic_disjoint']=model(tdis,g,'logistic')
    for p,pr in probs.items():masks[p]=rankmask(w*pr,K,keylist)
    for p,mask in masks.items():
        a,b=summarize(w,l,mask);m=dict(baseline=y,horizon=h,policy=p,K=K,capture_MW=a,upper_MW=b,capacity_MW=w.sum(),prior_simple=prior,known_n=int((l!='?').sum()),unknown_n=int((l=='?').sum()),train_n=len(tr),train_disjoint_n=len(tdis))
        if p in probs:
            known=l!='?';yy=(l[known]=='D').astype(int);pp=probs[p][known];m.update(brier=brier_score_loss(yy,pp),AUC=roc_auc_score(yy,pp) if len(set(yy))==2 else np.nan,AP=average_precision_score(yy,pp))
        mrows.append(m)
        for ref,qmask in masks.items():
          if p==ref:continue
          d,lo,hi=bounds(w,l,mask,qmask);contrasts.append(dict(baseline=y,horizon=h,policy=p,ref=ref,delta_MW=d,lo_MW=lo,hi_MW=hi,delta_pp=100*d/w.sum(),lo_pp=100*lo/w.sum(),hi_pp=100*hi/w.sum(),prior_simple=(ref==prior)))
        for i,row in enumerate(g.itertuples()):predrows.append(dict(baseline=y,horizon=h,plant_id=row.plant_id,generator_id=row.generator_id,policy=p,selected=bool(mask[i]),prob=probs[p][i] if p in probs else None))
    for p in ['IHFI_ind','RF']:
        a=masks[p];b=masks['logistic'];d,lo,hi=bounds(w,l,a,b)
        audits.append(dict(baseline=y,horizon=h,policy=p,ref='logistic',**audit(w,l,a,b,rng,g.union_activity.to_numpy())))
        # paired plant cluster bootstrap, fixed selection and known-late contrast
        df=pd.DataFrame({'plant':g.plant_id,'d':w*(a.astype(int)-b.astype(int))*(l=='D'),'w':w}).groupby('plant')[['d','w']].sum();arr=df.to_numpy();ids=rng.integers(0,len(arr),size=(1000,len(arr)));sam=arr[ids].sum(axis=1);q=np.quantile(100*sam[:,0]/sam[:,1],[.025,.975]);boot.append(dict(baseline=y,horizon=h,policy=p,ref='logistic',lo_pp=q[0],hi_pp=q[1],replicates=1000))
csv(pd.DataFrame(train_audit),'R10_training_audit.csv');csv(pd.DataFrame(mrows),'R10_model_metrics.csv');csv(pd.DataFrame(contrasts),'R10_model_contrasts.csv');csv(pd.DataFrame(audits),'R10_evidence_budget.csv');csv(pd.DataFrame(boot),'R10_cluster_bootstrap.csv');csv(pd.DataFrame(predrows),'R10_policy_selection_PRIVATE.csv',True)
print('models',len(mrows),len(contrasts),flush=True)
# External common decision comparison: only exact stated distinct outcomes; no pooled score
ex=[];ex_audit=[];extra=[]
def compare(g,domain,baseline,horizon):
    if not len(g):return
    g=g.sort_values('id').reset_index(drop=True);w=g.w.to_numpy();l=g.label.to_numpy();K=math.ceil(len(g)*.1);c=g.cross.to_numpy();keys=g.id.to_list()
    masks={'size':rankmask(w,K,keys),'proximity':rankmask(1/c+1e-12*w,K,keys),'ratio':rankmask(w/c,K,keys)}
    for p,m in masks.items():
        a,b=summarize(w,l,m);d,lo,hi=bounds(w,l,m,masks['size'])
        ex.append(dict(source=domain,baseline=baseline,horizon=horizon,n=len(g),K=K,known_A=int((l=='A').sum()),known_D=int((l=='D').sum()),unknown=int((l=='?').sum()),capacity_MW=float(w.sum()),late_MW=float(w[l=='D'].sum()),unknown_MW=float(w[l=='?'].sum()),policy=p,capture_MW=a,upper_MW=b,delta_size_MW=d,lo_MW=lo,hi_MW=hi))
    ex_audit.append(dict(source=domain,baseline=baseline,horizon=horizon,policy='ratio',ref='size',**audit(w,l,masks['ratio'],masks['size'],rng)))
    extra.append(g.assign(source=domain,baseline=baseline,horizon=horizon))
def endof(y):return pd.Timestamp(f'{y}-12-31')
# ERCOT data, maybe schema differences: unify field names, preserve exact
z=zipfile.ZipFile(I/'ercot.zip'); ls=[]
for f in z.namelist():
 if f.endswith('.parquet'):ls.append(pd.read_parquet(io.BytesIO(z.read(f))))
erc=pd.concat(ls,ignore_index=True);erc['queue_id']=erc.queue_id.astype(str);erc['snap']=pd.PeriodIndex(erc.snapshot_month.astype(str),freq='M').to_timestamp('M');erc['cod']=date(erc.projected_cod);erc['w']=num(erc.capacity_mw);erc['sync']=date(erc.approved_for_synchronization);erc['energ']=date(erc.approved_for_energization)
assert not erc.duplicated(['queue_id','snap']).any()
ercs=[]
for y in range(2018,2025):
 for h in (12,24):
    H=y+h//12
    if H>2025:continue
    b=erc[erc.snap.eq(endof(y))].copy();b=b[(b.cod>=pd.Timestamp(f'{y+1}-03-01'))&(b.cod<=endof(H))&(b.w>0)]
    end=erc[erc.snap.eq(endof(H))][['queue_id','cod','county','fuel']].rename(columns={'cod':'end_cod','county':'end_county','fuel':'end_fuel'})
    g=b.merge(end,on='queue_id',how='left',validate='one_to_one')
    conflict=(g.county.notna()&g.end_county.notna()&g.county.ne(g.end_county))|(g.fuel.notna()&g.end_fuel.notna()&g.fuel.ne(g.end_fuel))
    g['label']=np.where(g.end_cod.notna()&~conflict,np.where(g.end_cod>endof(H),'D','A'),'?')
    g['cross']=((H-g.cod.dt.year)*12+13-g.cod.dt.month).astype(int);g['id']=g.queue_id
    panel=erc[erc.snap.gt(endof(y))&erc.snap.le(endof(H))&erc.queue_id.isin(g.queue_id)].copy()
    sync=panel[panel.sync.gt(endof(y))&panel.sync.le(endof(H))&panel.sync.le(panel.snap)].queue_id.unique()
    energ=panel[panel.energ.gt(endof(y))&panel.energ.le(endof(H))&panel.energ.le(panel.snap)].queue_id.unique()
    ercs.append(dict(baseline=y,horizon=h,n=len(g),missing_end=int(g.end_cod.isna().sum()),identity_conflict=int(conflict.sum()),sync_observed_n=int(g.queue_id.isin(sync).sum()),energ_observed_n=int(g.queue_id.isin(energ).sum()),sync_positive_MW=float(g.loc[g.queue_id.isin(sync),'w'].sum()),energ_positive_MW=float(g.loc[g.queue_id.isin(energ),'w'].sum())))
    compare(g[['id','w','cross','label']],'ERCOT_revision',y,h)
csv(pd.DataFrame(ercs),'R10_ERCOT_milestones.csv')
print('ercot',len(erc),erc.queue_id.nunique(),len(ercs),flush=True)
# LBNL 2026 latest-only retrospective rows
lbn=pd.read_excel(I/'lbnl.xlsx','03. Complete Queue Data',header=1,dtype=str,keep_default_na=False)
lbn['id']=lbn.entity.str.strip()+'::'+lbn.q_id.str.strip()
lbn['w']=num(lbn.mw_1);lbn['proposed']=date(lbn.prop_date);lbn['request']=date(lbn.q_date);lbn['oper']=date(lbn.on_date);lbn['withdraw']=date(lbn.wd_date)
lbn['nonercot']=~(lbn.entity.str.contains('ERCOT',case=False)|lbn.region.str.contains('ERCOT',case=False))
lbn['validid']=~lbn.id.duplicated(keep=False)&lbn.q_id.str.strip().ne('')&~lbn.q_id.str.lower().str.contains('not assigned|unknown|not available')
eligible=lbn[lbn.nonercot & lbn.validid & lbn.type_2.eq('')&lbn.type_3.eq('') & (lbn.w>0)].copy()
def llabels(g,y,H):
    oper=g.oper; wd=g.withdraw
    op=g.q_status.str.lower().eq('operational')&oper.notna()&oper.gt(endof(y))&wd.isna()
    wdraw=g.q_status.str.lower().eq('withdrawn')&wd.gt(endof(y))&wd.le(endof(H))&oper.isna()
    return np.where(op,np.where(oper.le(endof(H)),'A','D'),np.where(wdraw,'D','?'))
for y in range(2018,2025):
 H=y+1;g=eligible[eligible.request.le(endof(y))&eligible.proposed.ge(pd.Timestamp(f'{H}-03-01'))&eligible.proposed.le(endof(H))].copy()
 g['cross']=13-g.proposed.dt.month;g['label']=llabels(g,y,H)
 compare(g[['id','w','cross','label']],'LBNL_latest_retrospective',y,12)
# Survivorship-selected panel with archived 2024 projected and capacity; 2024 calendar publication, target 2025.
old=read(R/'data/LBNL_4464.csv');old['id']=old['key'];old['w']=num(old.baseline_mw_2024);old['planned']=date(old.prop_date_2024);old['qdate']=date(old.q_date_2024)
old=old[(old.strict_qdate_state=='1')&(~old.entity.str.contains('ERCOT',case=False))&old.w.gt(0)&old.qdate.le(endof(2024))&old.planned.ge(pd.Timestamp('2025-03-01'))&old.planned.le(endof(2025))]
link=lbn[lbn.validid][['id','q_status','oper','withdraw','state','q_date','entity']]
g=old.merge(link,on='id',how='left',validate='one_to_one',suffixes=('','_current'));g['q_status']=g.q_status_current.fillna('') if 'q_status_current' in g else g.q_status.fillna('')
g.loc[g.state.ne(g.state_2024)|date(g.q_date).ne(g.qdate),'q_status']=''
g['cross']=13-g.planned.dt.month;g['label']=llabels(g,2024,2025)
compare(g[['id','w','cross','label']],'LBNL_2024_survivorship',2024,12)
csv(pd.DataFrame(ex),'R10_external_comparisons.csv');csv(pd.DataFrame(ex_audit),'R10_external_evidence_budget.csv');csv(pd.concat(extra,ignore_index=True),'R10_external_records_PRIVATE.csv',True)
js(dict(ercot_rows=len(erc),ercot_unique_ids=erc.queue_id.nunique(),ercot_snapshot_months=erc.snap.nunique(),ercot_fetched_at_min=str(erc.fetched_at.min()),ercot_fetched_at_max=str(erc.fetched_at.max()),lbnl_rows=len(lbn),lbnl_nonercot=int(lbn.nonercot.sum()),lbnl_unique_valid=int(lbn.validid.sum()),lbnl_eligible_single_resource=len(eligible),lbnl_2024_survivorship_matched=len(g)), 'R10_external_intake.json')
print('external comparisons',len(ex),len(ex_audit),flush=True)
# inherited empirical context only, exact archived outputs copied separately; no rerun.
print('DONE',flush=True)
