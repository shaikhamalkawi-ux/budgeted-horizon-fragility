"""Generate independent Python exact fixtures, compare against the JS implementation."""
import json, subprocess, random
from pathlib import Path
from fractions import Fraction as F
from bhf_toolkit import scaled_weights,curve,audit,ihfi,coupling_bounds,stratified_coupling_bounds,split_curve,fractional_integrated,critical
P=Path(__file__).resolve().parent
cases=json.loads((P/'synthetic_benchmark.json').read_text())
rng=random.Random(4620404)
for _ in range(40):
    n=rng.randint(1,8)
    cases.append(dict(cost=[rng.randint(1,6) for _ in range(n)],capacity_decimal=[format(rng.randint(1,500)/100,'.2f') for _ in range(n)]))
out=[]
for i,r in enumerate(cases):
    c=r['cost'];w,s=scaled_weights(r['capacity_decimal']); C=sum(map(int,w)); n=len(c);beta=F(['0.5','1.2','2.35'][i%3]);B=int(beta*n);k=1+i%6
    groups=[str(j%3) for j in range(n)]
    a=curve(c,w,max(sum(c),B));V,E,A=audit(c,w,B);lo,hi=coupling_bounds(c,w,B);gl,gu=stratified_coupling_bounds(c,w,groups,B)
    res={'IHFI':str(ihfi(a,C,n,beta)),'worst':str(F(V,C)),'global':[str(ihfi(lo,C,n,beta)),str(ihfi(hi,C,n,beta))],'stratified':[str(ihfi(gl,C,n,beta)),str(ihfi(gu,C,n,beta))],'capacity':str(F(C,s)),'split':{'factor':k,'IHFI':str(ihfi(split_curve(c,w,k,int(beta*n*k)),k*C,k*n,beta)),'fractional':str(fractional_integrated(c,w,beta)),'gap_bound':str(F(max(map(int,w)),k*C))},'critical':{q:critical(a,C,q) for q in ['0.1','0.2','0.5','1']},'profile':[{'budget':j,'actual':str(F(int(a[j]),C)),'lower':str(F(int(lo[j]),C)),'upper':str(F(int(hi[j]),C)),'group_lower':str(F(int(gl[j]),C)),'group_upper':str(F(int(gu[j]),C))} for j in range(B+1)],'records':[{'possible':(av is not None and av>=F(19,20)*V) if V else None,'necessary':e<F(19,20)*V if V else None,'exclusion':str(F(V-e,C)),'best_excluding':str(F(e,s)),'best_including':None if av is None else str(F(av,s))} for e,av in zip(E,A)]}
    out.append({'rows':[dict(record_id=str(j),capacity=val,planned_year=str(2031-ci),group=g) for j,(val,ci,g) in enumerate(zip(r['capacity_decimal'],c,groups))],'beta':str(float(beta)),'k':k,'expected':res})
subprocess.run(['node',str(P.parent/'docs/test-bhf.js')],input=json.dumps(out),text=True,check=True)
