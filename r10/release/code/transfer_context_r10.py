"""New descriptive application of the same fixed-K paired bounds to archived source-derived data.
No physical commissioning inference. Never aggregate MWac/MWel/MtCO2/year.
"""
from pathlib import Path
import pandas as pd,numpy as np,math
root=Path(__file__).resolve().parents[2];r=root/'work/r09/data';o=root/'release/results'
rows=[]
def add(data,source,unit,base,H,idcol,wcol,pcol,endcol=None,status=None):
    d=data.copy();d['w']=pd.to_numeric(d[wcol],errors='coerce');d['p']=pd.to_numeric(d[pcol],errors='coerce')
    d=d[d.w.gt(0)&d.p.gt(base)&d.p.le(H)].copy()
    if status is not None:d=d[d[status[0]].isin(status[1])]
    d=d.sort_values(idcol);assert not d[idcol].duplicated().any()
    if d.empty:return
    w=d.w.to_numpy();c=H-d.p.to_numpy()+1;n=len(d);K=math.ceil(.1*n)
    if endcol:
        end=pd.to_numeric(d[endcol],errors='coerce')
        l=np.where(end.notna(),np.where(end.gt(H),'D','A'),'?')
    else:l=np.full(n,'?')
    a=np.zeros(n,bool);b=a.copy();a[np.argsort(-w,kind='stable')[:K]]=True;b[np.argsort(-w/c,kind='stable')[:K]]=True
    cf=w*(b.astype(int)-a.astype(int));known=l=='D';u=l=='?';dlt=cf[known].sum()
    rows.append(dict(source=source,unit=unit,baseline=base,horizon=H,n=n,K=K,capacity=w.sum(),known_D=int(known.sum()),unknown=int(u.sum()),size_capture=w[a&known].sum(),ratio_capture=w[b&known].sum(),delta_ratio_size=dlt,lo=dlt+np.minimum(cf[u],0).sum(),hi=dlt+np.maximum(cf[u],0).sum(),width=np.abs(cf[u]).sum(),interpretation='reported projection crosses horizon' if endcol else 'all actual outcomes unknown: one snapshot only'))
cc=pd.read_csv(r/'expanded_pairwise_2025_2026.csv');print('CCUS types/status',cc.Status.value_counts().to_dict())
# Only states still planned / under construction, no mixing storage-only and capture scopes.
for H in [2027,2030]:
 add(cc[cc.Project_type_2025.isin(['Full chain','Capture'])],'IEA_matched_2025_26','Mt CO2/year',2025,H,'ID','IEA_est_capacity_2025','Operation_2025','Operation_2026',('Status',['Planned','Under construction']))
h=pd.read_csv(r/'H2_primary190.csv');print('H2 status',h.status.value_counts().to_dict())
for H in [2023,2025]:add(h,'H2_matched_2021_23','MWel',2021,H,'reference','baseline_capacity_mwel_2021','online_2021','online_2023')
g=pd.read_csv(r/'source_gem/GEM_solar_feb2026_MWac_PV.csv');print('GEM status',g.status.value_counts().to_dict())
for H in [2027,2030]:add(g,'GEM_single_2026','MWac',2026,H,'phase_id','capacity_MWac','year')
pd.DataFrame(rows).to_csv(o/'R10_old_domain_transfer.csv',index=False,float_format='%.10g')
print(pd.DataFrame(rows).to_string(index=False))
