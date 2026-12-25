"""Independent Decimal/set verification from private linked rows and selected IDs.
Does not rerun prior R09 experiments; checks new aggregate tables.
"""
from pathlib import Path
import csv,json,math
from decimal import Decimal as D
from collections import defaultdict
p=Path(__file__).resolve().parents[1];res=p/'results';priv=p/'private'
def rows(f): return list(csv.DictReader(open(f,encoding='utf-8')))
def dec(x):return D(str(x))
def close(a,b): return abs(dec(a)-dec(b))<=D('0.002')
def cs(r):return (r['baseline_year'],r['horizon_months'])
def k(r):return (r['plant_id'],r['generator_id'])
a=rows(priv/'R10_activity_linkage_PRIVATE.csv');groups=defaultdict(dict)
for r in a:
 assert k(r) not in groups[cs(r)];groups[cs(r)][k(r)]=r
assert sum(map(len,groups.values()))==9061
sel=defaultdict(set)
for r in rows(priv/'R10_policy_selection_PRIVATE.csv'):
 if r['selected']=='True':sel[(r['baseline'],r['horizon'],r['policy'])].add(k(r))
counts=defaultdict(int)
for r in rows(res/'R10_model_metrics.csv'):
 case=(r['baseline'],r['horizon']);g=groups[case];s=sel[(*case,r['policy'])]
 assert len(s)==math.ceil(.1*len(g))==int(r['K'])
 v=sum((dec(g[i]['capacity_MW']) for i in s if g[i]['outcome']=='D'),D(0));u=v+sum((dec(g[i]['capacity_MW']) for i in s if g[i]['outcome']=='?'),D(0))
 assert close(v,r['capture_MW']) and close(u,r['upper_MW']);counts['fixed_K_and_capture']+=1
for r in rows(res/'R10_model_contrasts.csv'):
 case=(r['baseline'],r['horizon']);g=groups[case];s=sel[(*case,r['policy'])];t=sel[(*case,r['ref'])]
 sd=s-t;td=t-s
 val=sum((dec(g[i]['capacity_MW']) for i in sd if g[i]['outcome']=='D'),D(0))-sum((dec(g[i]['capacity_MW']) for i in td if g[i]['outcome']=='D'),D(0))
 lo=val-sum((dec(g[i]['capacity_MW']) for i in td if g[i]['outcome']=='?'),D(0));hi=val+sum((dec(g[i]['capacity_MW']) for i in sd if g[i]['outcome']=='?'),D(0))
 assert all(close(x,r[n]) for x,n in [(val,'delta_MW'),(lo,'lo_MW'),(hi,'hi_MW')]);counts['paired_interval']+=1
for r in rows(res/'R10_evidence_budget.csv'):
 case=(r['baseline'],r['horizon']);g=groups[case];s=sel[(*case,r['policy'])];t=sel[(*case,r['ref'])]
 weights=sorted([dec(x['capacity_MW']) if i in (s^t) else D(0) for i,x in g.items() if x['outcome']=='?'],reverse=True)
 q=math.ceil(len(weights)/4);assert q==int(r['Q'])
 assert close(sum(weights),r['width_MW']) and close(sum(weights[:q]),r['best_reduction_MW']);counts['audit_optimality']+=1
for r in rows(res/'R10_activity_summary.csv'):
 g=[x for x in groups[(r['baseline'],r['horizon'])].values() if x['outcome']==r['outcome']]
 assert len(g)==int(r['n'])
 for field in ['gen_cov','gen_within','epa_strict','epa_within','union_activity']:
  v=[x for x in g if x[field]=='True'];assert len(v)==int(r[field+'_n'])
  assert close(sum(dec(x['capacity_MW']) for x in v),r[field+'_MW']);counts['activity_counts_and_MW']+=1
e=defaultdict(list)
for r in rows(priv/'R10_external_records_PRIVATE.csv'):e[(r['source'],r['baseline'],r['horizon'])].append(r)
for r in rows(res/'R10_external_comparisons.csv'):
 g=e[(r['source'],r['baseline'],r['horizon'])];K=math.ceil(.1*len(g));assert len(g)==int(r['n']) and K==int(r['K'])
 assert sum(x['label']=='?' for x in g)==int(r['unknown'])
 # Independent score ordering, exact Decimal decimal division; proximity ties by descending capacity.
 score=lambda x: (-dec(x['w']),x['id']) if r['policy']=='size' else (dec(x['cross']),-dec(x['w']),x['id']) if r['policy']=='proximity' else (-dec(x['w'])/dec(x['cross']),x['id'])
 s=sorted(g,key=score)[:K]
 c=sum((dec(x['w']) for x in s if x['label']=='D'),D(0));u=c+sum((dec(x['w']) for x in s if x['label']=='?'),D(0))
 assert close(c,r['capture_MW']) and close(u,r['upper_MW']),(r,c,u)
 counts['external_capture']+=1
out={'passed':sum(counts.values()),'checks':dict(counts),'scope':'independent Decimal/set arithmetic on new private linkage and policy/external rows; not independent re-adjudication of commercial operation'}
(res/'R10_independent_empirical_QA.json').write_text(json.dumps(out,indent=2));print(out)
