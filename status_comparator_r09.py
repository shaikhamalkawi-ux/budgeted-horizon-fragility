"""Exploratory, post-protocol comparator: historically estimated status-stratum late frequency.
Uses only mature earlier same-horizon source states; shrink 10 pseudo-observations
toward the observed global late frequency; unknowns not assigned. Not confirmatory.
"""
import argparse,math
from pathlib import Path
from fractions import Fraction as F
import pandas as pd,numpy as np
from experiment_r09 import metrics,diffbounds,POL,BASE,scaled_weights
p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
r=pd.read_csv(a.data/'R09_followup_records.csv',dtype={'generator_id':str,'plant_id':str,'capacity_MW':str},keep_default_na=False)
rr=pd.read_csv(a.data/'R09_private_rankings.csv',dtype={'generator_id':str,'plant_id':str},keep_default_na=False)
rr=rr.rename(columns={'baseline':'baseline_year','horizon':'horizon_months'})
r=r[r.primary_march==1].copy();r['numeric_plant']=r.plant_id.astype(int)
r=r.merge(rr,on=['baseline_year','horizon_months','plant_id','generator_id'],validate='one_to_one')
out=[]
for (y,h),g in r.groupby(['baseline_year','horizon_months']):
 g=g.sort_values(['numeric_plant','generator_id']);n=len(g);K=math.ceil(.1*n)
 w,sc=scaled_weights(g.capacity_MW.tolist());w=w.astype(np.int64);lab=g.outcome.to_numpy()
 tr=r[(r.horizon_months==h)&(r.baseline_year+h//12+1<=y)&(r.outcome!='?')]
 ctr={s:(len(k),int((k.outcome=='D').sum())) for s,k in tr.groupby('baseline_status')}
 p0=F(int((tr.outcome=='D').sum()),len(tr)) if len(tr) else F(1,2)
 score=[int(w[i])*(F(ctr.get(s,(0,0))[1])+10*p0)/(ctr.get(s,(0,0))[0]+10) for i,s in enumerate(g.baseline_status)]
 rank=sorted(range(n),key=lambda i:(-score[i],i));mask=np.isin(np.arange(n),rank[:K])
 a0=metrics(w,lab,mask)
 for ref in POL+BASE:
  other=g[ref+'_rank'].to_numpy()<=K
  m=metrics(w,lab,other);lo,hi=diffbounds(w,lab,mask,other)
  out.append(dict(baseline=y,horizon=h,K=K,training_known=len(tr),training_years=';'.join(map(str,sorted(tr.baseline_year.unique()))),ref=ref,status_capture_MW=a0['captured_definite']/sc,reference_capture_MW=m['captured_definite']/sc,delta_MW=(a0['captured_definite']-m['captured_definite'])/sc,delta_lo_MW=lo/sc,delta_hi_MW=hi/sc))
pd.DataFrame(out).to_csv(a.out/'R09_exploratory_status.csv',index=False,float_format='%.10g')
print('Exploratory status comparator cases:',len(out)//7)
