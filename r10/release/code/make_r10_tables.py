from pathlib import Path
import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
matplotlib.rcParams.update({'pdf.fonttype':42,'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
p=Path(__file__).resolve().parents[1];r=p/'results';l=p/'latex';(l/'figures').mkdir(exist_ok=True)
m=pd.read_csv(r/'R10_model_metrics.csv');c=pd.read_csv(r/'R10_model_contrasts.csv');a=pd.read_csv(r/'R10_activity_summary.csv');e=pd.read_csv(r/'R10_external_comparisons.csv');q=pd.read_csv(r/'R10_evidence_budget.csv')
f=lambda x:f'{x:,.1f}'
esc=lambda x:str(x).replace('_',r'\_').replace('%',r'\%')
models=['BHF_ind','IHFI_ind','BHF_group','IHFI_group','stage','RF','logistic_disjoint']
names={'BHF_ind':'BHF-I','IHFI_ind':'IHFI-I','BHF_group':'BHF-G','IHFI_group':'IHFI-G','stage':'Stage','RF':'RF','logistic_disjoint':'Logit (disjoint)'}
z=[]
for k in models:
 g=c[(c.policy==k)&(c.ref=='logistic')]; mm=m[m.policy==k]
 z.append(f"{names[k]} & {(g.delta_MW>1e-8).sum()}/8 & {(g.lo_MW>1e-8).sum()}/8 & {g.delta_pp.mean():+.2f} & "+(f'{mm.brier.mean():.3f}' if mm.brier.notna().any() else '--')+r' \\')
(l/'table_models.tex').write_text('\n'.join(z)+'\n')
agg=a.groupby('outcome').sum(numeric_only=True)
z=[]
for k,n in [('A','Commissioned'),('D','Not commissioned'),('?','Unresolved')]:
 d=agg.loc[k];z.append(f"{n} & {int(d.n):,} & {int(d.gen_within_n)} & {int(d.epa_within_n)} & {int(d.union_activity_n)} & {f(d.union_activity_MW)}"+r' \\')
(l/'table_activity.tex').write_text('\n'.join(z)+'\n')
z=[]
for src,g in e[e.policy=='ratio'].groupby('source'):
 n={'ERCOT_revision':'ERCOT projections','LBNL_latest_retrospective':'LBNL latest-only','LBNL_2024_survivorship':'LBNL matched survivors'}[src]
 z.append(f'{n} & {len(g)} & {g.n.sum():,} & {g.unknown.sum():,} & {(g.delta_size_MW>1e-8).sum()} & {(g.lo_MW>1e-8).sum()}'+r' \\')
(l/'table_external.tex').write_text('\n'.join(z)+'\n')
# Main figure exact partial-identification interval in percentage points of baseline MW; not confidence intervals.
fig,ax=plt.subplots(figsize=(6.9,2.65));case=c[c.policy.eq('RF')&c.ref.eq('logistic')][['baseline','horizon']].copy();labs=[f'{y}/{h}' for y,h in case.itertuples(index=False)];t=np.arange(len(labs))
for k,off,clr,lbl in [('IHFI_ind',-.13,'#16727a','IHFI-I vs logit'),('RF',.13,'#c67927','RF vs logit')]:
 g=c[(c.policy==k)&(c.ref=='logistic')].sort_values(['baseline','horizon'])
 ax.errorbar(t+off,g.delta_pp,yerr=[g.delta_pp-g.lo_pp,g.hi_pp-g.delta_pp],fmt='o',color=clr,capsize=3,label=lbl,linewidth=1.3,markersize=4)
ax.axhline(0,color='#606b75',lw=.8,ls='--');ax.set_xticks(t,labs,rotation=35,ha='right');ax.set_ylabel('Difference (pp of baseline MW)');ax.set_xlabel('December baseline / horizon (months)');ax.legend(loc='upper left',ncols=2,frameon=False);fig.tight_layout();fig.savefig(l/'figures/R10_contrast.pdf');plt.close(fig)
# Supplement detail tables
def tab(name,frame,cols,spec,header,fmt=None):
 z=[r'\begin{center}\small',r'\begin{tabular}{'+spec+'}',r'\toprule',header+r'\\\midrule']
 for _,v in frame.iterrows():
  fields=[]
  for k in cols:
   value=v[k]
   fields.append((fmt[k](value) if fmt and k in fmt else esc(value)) if pd.notna(value) else '--')
  z.append(' & '.join(fields)+r' \\')
 z+= [r'\bottomrule\end{tabular}\end{center}'];(l/name).write_text('\n'.join(z)+'\n')
train=pd.read_csv(r/'R10_training_audit.csv')
tab('supp_train.tex',train,['baseline','horizon','n','K','train_known','train_max_member_date','train_distinct_plant'],'rrrrrlr','Year & $h$ & $n$ & $K$ & Train & Last file date & Plants')
z=c[(c.policy.isin(['IHFI_ind','RF','stage','logistic_disjoint']))&(c.ref=='logistic')].copy();z['policy']=z.policy.map(names)
tab('supp_contrasts.tex',z,['baseline','horizon','policy','delta_MW','lo_MW','hi_MW'],'rrlrrr','Year & $h$ & Policy & $\\Delta$ MW & Lower & Upper',{k:f for k in ['delta_MW','lo_MW','hi_MW']})
z=q.copy();z['policy']=z.policy.map(names)
tab('supp_audit.tex',z,['baseline','horizon','policy','unknown_n','Q','width_MW','best_reduction_MW','size_reduction_MW','random_mean_reduction_MW'],'rrlrrrrrr','Year & $h$ & Policy & Unk. & $Q$ & Width & Coeff. & Size & Random',{k:f for k in ['width_MW','best_reduction_MW','size_reduction_MW','random_mean_reduction_MW']})
for src,g in e[e.policy=='ratio'].groupby('source'):
 tab('supp_ext_'+src+'.tex',g,['baseline','horizon','n','known_A','known_D','unknown','delta_size_MW','lo_MW','hi_MW'],'rrrrrrrrr','Year & $h$ & $n$ & A & D & ? & Diff. & Lower & Upper',{k:f for k in ['delta_size_MW','lo_MW','hi_MW']})
tab('supp_old.tex',pd.read_csv(r/'R10_old_domain_transfer.csv'),['source','unit','horizon','n','unknown','delta_ratio_size','lo','hi'],'llrrrrrr','Source & Unit & $H$ & $n$ & ? & Diff. & Lower & Upper',{k:f for k in ['delta_ratio_size','lo','hi']})
print('tables and figure built')
