"""Reproduce just one existing R12 mask/pair, not a new empirical study.
Run from repo root: python docs/extract_certification_example.py
The public fixture has only de-keyed numerical fields.
"""
import argparse, json, math, hashlib
from pathlib import Path
from itertools import combinations
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def extract(source):
    # Match the frozen R12 protocol (run_r12.py) and deterministic coefficient/cost order.
    digest=hashlib.sha256(Path(source).read_bytes()).hexdigest()
    assert digest=="47175fdcbc886df77366c384bd807c5e6a2d444df36cca52feb2f8f6879c9d13", "Frozen public cohort hash mismatch"
    df=pd.read_csv(source)
    w=df.capacity_tenth.to_numpy(dtype=np.int64)
    z=df.label.map({'A':0,'D':1,'?':-1}).to_numpy(dtype=np.int64)
    known=np.flatnonzero(z>=0)
    p,q='ratio','size'; a=w*(df['sel_'+p].to_numpy(dtype=np.int64)-df['sel_'+q].to_numpy(dtype=np.int64))
    def interval(v):
        return [int(np.dot(a[v>=0],v[v>=0])+np.minimum(a[v<0],0).sum()),int(np.dot(a[v>=0],v[v>=0])+np.maximum(a[v<0],0).sum())]
    rng=np.random.default_rng(np.random.SeedSequence([13112,2023,24,0,10,0]))
    ids=np.sort(rng.choice(known,math.ceil(.10*len(known)),replace=False,p=None))
    obs=z.copy();obs[ids]=-1;c=rng.integers(2,5,size=len(ids),dtype=np.int64);random=rng.random(len(ids))
    order=np.argsort(-abs(a[ids])/c,kind='stable')
    initial=interval(obs); original=interval(z)
    assert initial[0]<0<initial[1] and original[1]<0
    # Independently enumerate the two chosen attempts with every failure subset up to one.
    selected=order[:2]; trials=[]
    for failed in [(),(0,),(1,)]:
        xx=obs.copy(); steps=[{'cost':0,'bounds':initial,'response':'start'}]; cost=0
        for j,k in enumerate(selected):
            cost+=int(c[k]); v=int(z[ids[k]])
            if j not in failed: xx[ids[k]]=v
            steps.append({'cost':cost,'bounds':interval(xx),'response':'inconclusive' if j in failed else 'registry-late' if v==1 else 'registry-not-late'})
        assert steps[-1]['bounds'][1]<0
        trials.append({'failed_attempt':failed[0]+1 if failed else 0,'steps':steps})
    # One attempt is never robust to one failure; two suffice for this fixed order.
    assert int(c[selected].sum())==5 and all(x['steps'][-1]['bounds'][1]<0 for x in trials)
    def robust_prefix(ordered):
        g=[]; pay=0
        for k in ordered:
            v=int(z[ids[k]]);x=int(a[ids[k]]);g.append(max(0,x)-x*v);pay+=int(c[k])
            if initial[1]-sum(g)+max(g)<0: return pay
    # For this example the recovered original interval is strictly negative.
    result={'source_sha256':digest,'case':'2023/24 uniform 10%, replicate 0, ratio vs size','baseline':2023,'horizon_months':24,'seed':[13112,2023,24,0,10,0],'policy_A':p,'policy_B':q,'known_count':len(known),'masked_count':len(ids),'total_cost':int(c.sum()),'initial':initial,'original':original,'masked_influential':int(sum(a[ids]!=0)),'original_unresolved_influential':int(sum(a[z<0]!=0)),'attempts':[{'number':j+1,'coefficient_tenth':int(a[ids[k]]),'cost':int(c[k]),'known_response':int(z[ids[k]])} for j,k in enumerate(selected)],'trials':trials,'coefficient_robust_cost':robust_prefix(order),'capacity_robust_cost':robust_prefix(np.argsort(-w[ids]/c,kind='stable')),'random_robust_cost':robust_prefix(np.argsort(-random,kind='stable')),'unit':'tenths of MW','scope':'Retrospective masked known EIA registry labels; hypothetical costs and failures; no genuinely unknown label imputed'}
    assert [result['coefficient_robust_cost'],result['capacity_robust_cost'],result['random_robust_cost']]==[5,5,184]
    return result
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,default=ROOT/'ctc-v0.13.0/data/eia_r12/cohort_2023_24.csv');parser.add_argument('--output',type=Path);args=parser.parse_args()
    result=extract(args.source); out=json.dumps(result,indent=2)+'\n'
    if args.output: args.output.write_text(out)
    else: print(out,end='')
