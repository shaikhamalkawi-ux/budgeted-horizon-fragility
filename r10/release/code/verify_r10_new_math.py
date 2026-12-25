"""Independent exhaustive verification of variable-cost reveal-budget and constrained set bounds."""
from itertools import product,combinations
from random import Random
from pathlib import Path
import json
r=Random(10121226); counts={'knapsack_vs_enumeration':0,'signed_bounds_vs_exhaustive':0,'nested_feasible_bounds':0,'width_reduction':0,'joint_bounds_contained':0,'joint_infeasibility_detected':0}
for _ in range(240):
 n=r.randint(2,9);c=[r.randint(-20,20) for _ in range(n)];cost=[r.randint(1,5) for _ in c];budget=r.randint(0,sum(cost));truth=[r.randrange(2) for _ in c];known={i:truth[i] for i in range(n) if r.random()<.3};u=[i for i in range(n) if i not in known]
 states=[z for z in product((0,1),repeat=n) if all(z[i]==v for i,v in known.items())]
 vals=lambda zz:[sum(a*b for a,b in zip(c,z)) for z in zz]
 a=sum(c[i]*v for i,v in known.items());lo=a+sum(min(c[i],0) for i in u);hi=a+sum(max(c[i],0) for i in u);v=vals(states)
 assert (lo,hi)==(min(v),max(v));counts['signed_bounds_vs_exhaustive']+=1
 dp=[0]*(budget+1)
 for i in u:
  for b in range(budget,cost[i]-1,-1):dp[b]=max(dp[b],dp[b-cost[i]]+abs(c[i]))
 best=max(sum(abs(c[i]) for i in s) for k in range(len(u)+1) for s in combinations(u,k) if sum(cost[i] for i in s)<=budget)
 assert dp[budget]==best;counts['knapsack_vs_enumeration']+=1
 S={i for i in u if r.random()<.3};nested=[z for z in states if all(z[i]==truth[i] for i in S)];v2=vals(nested)
 assert lo<=min(v2)<=max(v2)<=hi;counts['nested_feasible_bounds']+=1
 assert hi-lo-(max(v2)-min(v2))==sum(abs(c[i]) for i in S);counts['width_reduction']+=1
 # Coupled labels, same value in two positions. Might be infeasible, never silently assert feasible.
 jointly=[z for z in states if z[0]==z[1]]
 if jointly:
  v3=vals(jointly);assert lo<=min(v3)<=max(v3)<=hi;counts['joint_bounds_contained']+=1
 else:
  assert 0 in known and 1 in known and known[0]!=known[1];counts['joint_infeasibility_detected']+=1
out={'seed':10121226,'generated_instances':240,'checks':counts,'passed':sum(counts.values()),'scope':'synthetic exact enumeration, not empirical policy performance'}
p=Path(__file__).resolve().parents[1]/'results'/'R10_new_math_verification.json';p.write_text(json.dumps(out,indent=2));print(json.dumps(out))
