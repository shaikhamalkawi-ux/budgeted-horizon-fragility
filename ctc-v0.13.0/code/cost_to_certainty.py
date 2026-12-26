"""Domain-neutral, exact signed binary decision certification.
Integer coefficient units and positive integer attempt costs; probabilities affect priorities only.
Example: python code/cost_to_certainty.py examples/quality_control.json --budget 8 --failures 1
"""
import argparse, json, math
from pathlib import Path
import numpy as np
from decision_certification import interval, sign, directional, robust_plan, tail, oracle_cost, robust_sign

def parse(case):
    def integer(x,name,low=None,high=None):
        if type(x) is not int or (low is not None and x<low) or (high is not None and x>high):
            raise ValueError(f'{name}: expected bounded integer')
        return x
    d=integer(case.get('offset',0),'offset',-10**12,10**12)
    raw=case['records']
    if not isinstance(raw,list) or not 1<=len(raw)<=10000:raise ValueError('1–10000 records required')
    seen=set(); records=[]
    for j,r in enumerate(raw):
        rid=str(r.get('id',j+1))
        if not rid or rid in seen:raise ValueError(f'Duplicate or empty ID: {rid}')
        seen.add(rid)
        a=integer(r['coefficient'],'coefficient',-10**9,10**9)
        k=integer(r['cost'],'cost',1,1000000)
        p=r.get('probability',.5)
        if isinstance(p,bool) or not isinstance(p,(float,int)) or not math.isfinite(p) or not 0<=p<=1:raise ValueError('Probability in [0,1] required')
        status=r['label']
        if not (type(status) is int and status in (0,1) or status in ('?','U','X')):raise ValueError('Label must be 0, 1, ?, U (unavailable), or X (inconclusive)')
        truth=r.get('truth')
        if truth is not None and (type(truth) is not int or truth not in (0,1)):raise ValueError('Truth must be binary or absent')
        if truth is not None and type(status) is int and truth!=status:raise ValueError('Truth/observed label conflict')
        records.append(dict(id=rid,coefficient=a,cost=k,probability=p,label=status,truth=truth))
    return d,records

def report(case,budget,failures,method='coefficient'):
    if type(budget) is not int or not 0<=budget<=200000 or type(failures) is not int or failures<0:raise ValueError('Nonnegative integer budget (<=200000) and failure cap required')
    d,r=parse(case); a=np.array([x['coefficient'] for x in r],dtype=np.int64)
    labels=np.array([x['label'] if type(x['label']) is int else -1 for x in r],dtype=np.int64)
    lo,hi=interval(a,labels);lo+=d;hi+=d
    p=np.array([x['probability'] for x in r]); c=np.array([x['cost'] for x in r]); u=[i for i,x in enumerate(r) if x['label']=='?']; v=abs(a)
    pred=d+sum(int(a[i])*(labels[i] if labels[i]>=0 else p[i]) for i in range(len(r)))
    plus=np.where(a>=0,p,1-p)*v
    scores={'coefficient':v/c,'variance':v.astype(float)**2*p*(1-p)/c,'directional':(plus if pred>=0 else v-plus)/c}
    if method not in scores:raise ValueError('Unsupported priority')
    priority=sorted(u,key=lambda i:(-scores[method][i],i))
    bp=min(budget,sum(int(c[i]) for i in u))
    if (len(u)+1)*max(1,bp)*min(len(u)+1,len(set(v[u].tolist()))+1)>80_000_000:raise ValueError('Exact batch resource cap exceeded; reduce budget/instance size')
    jj=robust_plan(v[u],c[u],bp,failures); chosen=[u[i] for i in jj]
    result={'case':case.get('name','Custom'),'unit':case.get('unit','units'),'interval':[lo,hi],'decision':{1:'first',-1:'second',0:'tie' if lo==hi==0 else 'unresolved'}[sign(lo,hi)],'priority_method':method,'operational_order':[r[i]['id'] for i in priority],'failure_cap':failures,'budget':budget,'width_batch':{'records':[r[i]['id'] for i in chosen],'cost':sum(int(c[i]) for i in chosen),'guaranteed_width_reduction':tail(v[chosen].tolist(),failures),'not_a_decision_certificate':True},'hindsight_reference':{'status':'not available without all auditable outcomes'}}
    if all(r[i]['truth'] in (0,1) for i in u):
        if (len(u)+1)*max(1,int(c[u].sum()))*min(len(u)+1,len(set(v[u].tolist()))+1)>80_000_000:raise ValueError('Hindsight exact resource cap exceeded')
        gp,gm=directional(a[u],[r[i]['truth'] for i in u])
        q=oracle_cost(lo,hi,gp,gm,c[u],failures)
        result['hindsight_reference']={'status':'retrospective only','min_cost':q,'attainable':q is not None,'chosen_batch_strict_sign':robust_sign(lo,hi,gp[jj],gm[jj],failures)}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('case',type=Path);p.add_argument('--budget',type=int,required=True);p.add_argument('--failures',type=int,default=0);p.add_argument('--method',choices=['coefficient','directional','variance'],default='coefficient');p.add_argument('--output',type=Path);a=p.parse_args()
    r=report(json.loads(a.case.read_text()),a.budget,a.failures,a.method)
    out=json.dumps(r,indent=2)+'\n'
    if a.output:a.output.write_text(out)
    else:print(out,end='')
if __name__=='__main__':main()
