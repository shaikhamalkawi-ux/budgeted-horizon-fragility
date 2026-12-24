"""CSV command-line interface; no network requests or automatic publication."""
import argparse,csv,json
from pathlib import Path
from fractions import Fraction
from . import scaled_weights,curve,audit,classify,critical,ihfi,coupling_bounds,concentration,stratified_coupling_bounds,split_curve,fractional_integrated

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path); p.add_argument('--horizon',type=int,required=True)
    p.add_argument('--beta',default='0.1'); p.add_argument('--severity',default='0.95')
    p.add_argument('--group-column',help='Optional CSV column for fixed within-group coupling bounds'); p.add_argument('--split-factor',type=int,default=1,help='Uniform resolution sensitivity, positive integer'); p.add_argument('--output',type=Path,required=True); args=p.parse_args()
    rows=list(csv.DictReader(args.csv.open(newline='',encoding='utf-8-sig')))
    if not rows or any(not r.get('record_id') for r in rows) or len(set(r['record_id'] for r in rows))!=len(rows): raise ValueError("Unique nonempty record IDs required")
    years=[int(r['planned_year']) for r in rows]; scaled_weights([r['capacity'] for r in rows])
    indices=[i for i,y in enumerate(years) if y<=args.horizon]
    if not indices: raise ValueError("Empty horizon cohort")
    subset=[rows[i] for i in indices]; c=[args.horizon-years[i]+1 for i in indices]
    w,scale=scaled_weights([r['capacity'] for r in subset]); C=sum(map(int,w)); n=len(c)
    beta=Fraction(args.beta); eta=Fraction(args.severity); B=int(beta*n)
    if not beta>0 or not 0<eta<=1 or args.split_factor<1: raise ValueError("Invalid beta/severity")
    # guard against accidental huge allocation; no truncation of requested computation
    if (n+1)*(B+1)>20_000_000 or sum(c)>2_000_000: raise ValueError("Requested DP exceeds CLI resource guard; use a smaller horizon/budget or custom implementation")
    a=curve(c,w,max(sum(c),B)); V,E,A=audit(c,w,B)
    P,N=classify(V,E,A,eta*V) if V else ([False]*n,[False]*n)
    lo,hi=coupling_bounds(c,w,B); out=args.output; out.mkdir(parents=True,exist_ok=True)
    def write(name,fields,data):
        with (out/name).open('w',newline='',encoding='utf-8') as f:
            wr=csv.DictWriter(f,fieldnames=fields);wr.writeheader();wr.writerows(data)
    report={'horizon':args.horizon,'n':n,'excluded_after_horizon':len(rows)-n,'capacity_exact':str(Fraction(C,scale)),
      'B':B,'worst_loss_fraction':str(Fraction(V,C)),'IHFI_exact':str(ihfi(a,C,n,beta)), 'IHFI_float':float(ihfi(a,C,n,beta)),
      'coupling_IHFI_min':float(ihfi(lo,C,n,beta)), 'coupling_IHFI_max':float(ihfi(hi,C,n,beta)),
      'critical_budgets':{q:critical(a,C,q) for q in ['0.1','0.2','0.5','1']},'concentration':concentration(w),
      'severity':str(eta),'membership_defined':V>0,'interpretation':'Conditional stress bound on supplied reported years; no forecast or causal prediction.'}
    if args.group_column:
        if any(args.group_column not in r or not r[args.group_column] for r in subset): raise ValueError("Missing group labels")
        groups=[r[args.group_column] for r in subset]
        gl,gu=stratified_coupling_bounds(c,w,groups,B)
        report['stratified_group_column']=args.group_column
        report['stratified_IHFI_bounds_exact']=[str(ihfi(z,C,n,beta)) for z in (gl,gu)]
    k=args.split_factor
    if k*n*(k*B+1)>20_000_000: raise ValueError("Split test exceeds CLI resource guard")
    split=split_curve(c,w,k,int(beta*k*n)); sr=ihfi(split,k*C,k*n,beta); upper=fractional_integrated(c,w,beta)
    report['resolution_sensitivity']={'split_factor':k,'IHFI_exact':str(sr),'fractional_limit_exact':str(upper),'gap_bound_exact':str(Fraction(max(map(int,w)),k*C))}
    assert 0<=upper-sr<=Fraction(max(map(int,w)),k*C)
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    write('profile.csv',['budget','loss_fraction','loss_fraction_exact','coupling_lower_exact','coupling_upper_exact'],[{'budget':i,'loss_fraction':float(Fraction(int(v),C)),'loss_fraction_exact':str(Fraction(int(v),C)),'coupling_lower_exact':str(Fraction(int(lo[i]),C)),'coupling_upper_exact':str(Fraction(int(hi[i]),C))} for i,v in enumerate(a[:B+1])])
    fields=['record_id','capacity','planned_year','crossing_cost','possible','necessary','exclusion_leverage_fraction','best_excluding_exact','best_including_exact']
    write('record_certificates.csv',fields,[dict(record_id=r['record_id'],capacity=r['capacity'],planned_year=r['planned_year'],crossing_cost=k,
      possible=p if V else '',necessary=m if V else '',exclusion_leverage_fraction=str(Fraction(V-e,C)),best_excluding_exact=str(Fraction(e,scale)),
      best_including_exact='' if av is None else str(Fraction(av,scale))) for r,k,p,m,e,av in zip(subset,c,P,N,E,A)])
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
