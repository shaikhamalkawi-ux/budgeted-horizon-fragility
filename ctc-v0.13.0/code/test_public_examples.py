"""Brute-force example certificates and reference costs, without historical inputs."""
from itertools import product, combinations
import json
from pathlib import Path
from cost_to_certainty import parse,report
root=Path(__file__).resolve().parents[1]; checks=0; summary=[]
for p in sorted((root/'examples').glob('*.json')):
    case=json.loads(p.read_text()); d,r=parse(case); A=[j for j,x in enumerate(r) if x['label']=='?']; allsets=[s for n in range(len(A)+1) for s in combinations(A,n)]
    def endpoints(J):
        fixed={j:x['label'] for j,x in enumerate(r) if type(x['label']) is int};fixed.update({j:r[j]['truth'] for j in J})
        missing=[j for j in range(len(r)) if j not in fixed]
        vals=[d+sum(r[j]['coefficient']*z for j,z in fixed.items())+sum(r[j]['coefficient']*z for j,z in zip(missing,zv)) for zv in product((0,1),repeat=len(missing))]
        return min(vals),max(vals)
    lo,hi=endpoints(()); costs={J:sum(r[j]['cost'] for j in J) for J in allsets}
    for f in range(3):
        gain={}; cert={}
        for J in allsets:
            ints=[endpoints(S) for S in allsets if set(S)<=set(J) and len(J)-len(S)<=f]
            gain[J]=min(hi-lo-(b-a) for a,b in ints); cert[J]=all(a>0 for a,b in ints) or all(b<0 for a,b in ints)
        expected=min((costs[J] for J in allsets if cert[J]),default=None)
        for budget in range(sum(r[j]['cost'] for j in A)+1):
            z=report(case,budget,f)
            assert z['interval']==[lo,hi];checks+=1
            assert z['hindsight_reference']['min_cost']==expected;checks+=1
            assert z['width_batch']['guaranteed_width_reduction']==max(gain[J] for J in allsets if costs[J]<=budget);checks+=1
        summary.append(dict(case=p.stem,failures=f,initial_interval=[lo,hi],hindsight_min_cost=expected))
print(json.dumps({'synthetic_examples':6,'checks':checks,'status':'PASS','results':summary},indent=2))
