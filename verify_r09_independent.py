"""Independent Decimal/set replay of primary model metrics, not the DP implementation."""
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
import argparse,csv,json,hashlib
Q=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,default=Q/'private_followup');ap.add_argument('--other-parser',type=Path);args=ap.parse_args();P=args.data
read=lambda p:list(csv.DictReader(p.open()))
def key(x,y,z):return (int(x),int(y),z)
r=defaultdict(dict);q=defaultdict(dict)
for x in read(P/'R09_followup_records.csv'):
 if x['primary_march']!='1':continue
 g=(int(x['baseline_year']),int(x['horizon_months']))
 k=(x['plant_id'],x['generator_id'])
 assert k not in r[g]
 r[g][k]=x
for x in read(P/'R09_private_rankings.csv'):
 g=(int(x['baseline']),int(x['horizon']));k=(x['plant_id'],x['generator_id']);assert k not in q[g];q[g][k]=x
m=read(Q/'results/R09_primary_policy_metrics.csv')
s={ (int(x['baseline']),int(x['horizon'])):x for x in read(Q/'results/R09_cohort_summary.csv') if x['cohort']=='primary'}
pol=['BHF_ind','IHFI_ind','BHF_group','IHFI_group','size','proximity','ratio']
checks=defaultdict(int)
for g,rr in r.items():
 rank=q[g]; assert rank.keys()==rr.keys()
 n=len(rr);K=(n+9)//10
 weights={k:D(x['capacity_MW']) for k,x in rr.items()}
 late={k for k,x in rr.items() if x['outcome']=='D'};unknown={k for k,x in rr.items() if x['outcome']=='?'}
 w=lambda keys:sum((weights[k] for k in keys),D(0))
 C=w(rr);d=w(late);u=w(unknown)
 for a,k in [('capacity_MW',C),('definite_late_MW',d),('unknown_MW',u)]:
  assert D(s[g][a])==k;checks['capacity_sum']+=1
 # Independent group contradictions
 by=defaultdict(list)
 for k,x in rr.items():by[k[0]].append(x)
 conflicts=0
 for xs in by.values():
  lo=max([0]+[int(x['crossing_months']) for x in xs if x['outcome']=='D'])
  hi=min([max(int(x['crossing_months']) for x in xs)]+[int(x['crossing_months'])-1 for x in xs if x['outcome']=='A'])
  conflicts+=lo>hi
 assert conflicts==int(s[g]['group_conflict_plants']);checks['group_conflict_replay']+=1
 sets={p:{k for k,x in rank.items() if int(x[p+'_rank'])<=K} for p in pol}
 assert all(len(a)==K for a in sets.values())
 for x in m:
  if (int(x['baseline']),int(x['horizon']))!=g:continue
  p=x['policy'];a=sets[p]
  v=w(a&late);up=v+w(a&unknown)
  assert D(x['captured_definite_MW'])==v and D(x['captured_upper_MW'])==up
  checks['policy_capture_replay']+=2
  if p in pol[:4]:
   for j in pol[4:]:
    t=sets[j];de=v-w(t&late);lo=de-w((t-a)&unknown);hi=de+w((a-t)&unknown)
    assert (D(x['delta_'+j+'_MW']),D(x['delta_'+j+'_lo_MW']),D(x['delta_'+j+'_hi_MW']))==(de,lo,hi)
    checks['paired_delta_replay']+=3
 # independent ranking and historical freeze
 for p in pol:
  assert sorted(int(x[p+'_rank']) for x in rank.values())==list(range(1,n+1));checks['rank_permutation']+=1
 for vy in s[g]['train_years'].split(';'):
  if vy:assert int(vy)+g[1]//12+1<=g[0];checks['release_lag_checks']+=1
# Separate workbook reading implementations produced byte-identical five factual outputs
for f in ['R09_followup_records.csv','R09_admission.csv','R09_identity_audit.csv','R09_monthly_crosscheck.csv','R09_source_counts.json']:
 if args.other_parser is not None:
  aa=(args.other_parser/f).read_bytes();bb=(P/f).read_bytes();assert aa==bb;checks['independent_parser_byte_equal']+=1
# The app main case and limited K case independently match browser observations.
row=lambda y,h,k,p:next(x for x in read(Q/'results/R09_policy_metrics.csv') if x['cohort']=='primary' and int(x['baseline'])==y and int(x['horizon'])==h and x['budget_mode']=='learned' and x['K_mode']==k and x['policy']==p)
a=row(2023,12,'pct10','IHFI_ind');b=row(2024,12,'K10','IHFI_ind')
assert (D(a['captured_definite_MW']),D(a['delta_best_MW']))==(D('12445.7'),D('959'))
assert (D(b['captured_upper_MW']),D(b['delta_best_MW']))==(D('3015'),D('-451.6'))
checks['live_app_python_values']=4
print(json.dumps(dict(checks),indent=2))
(Q/'results/R09_independent_verification.json').write_text(json.dumps(dict(checks),indent=2)+'\n')
