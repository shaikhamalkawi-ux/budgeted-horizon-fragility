"""Reconstruct minimal *anonymous* R12 replay inputs from public EIA-derived arrays.
No original keys, geography, technology, links, activity evidence or restricted workbooks.
Preserves frozen row order solely for seed/tie reproducibility."""
import argparse, csv, hashlib
from pathlib import Path
import pandas as pd

def prepare(source, out):
    src=Path(source); out=Path(out)
    for line in (src/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1)
        assert hashlib.sha256((src/name).read_bytes()).hexdigest()==digest, f'Hash mismatch: {name}'
    (out/'private').mkdir(parents=True,exist_ok=True); (out/'results').mkdir(exist_ok=True)
    with (out/'private/R10_activity_linkage_PRIVATE.csv').open('w',newline='') as ar, (out/'private/R10_policy_selection_PRIVATE.csv').open('w',newline='') as se:
        a=csv.writer(ar,lineterminator='\n'); s=csv.writer(se,lineterminator='\n')
        a.writerow(['baseline_year','horizon_months','plant_id','generator_id','capacity_MW','outcome'])
        s.writerow(['baseline','horizon','plant_id','generator_id','policy','selected','prob'])
        count=0; cases=0
        for p in sorted(src.glob('cohort_*.csv')):
            _,bs,hs=p.stem.split('_'); b,h=int(bs),int(hs); cases+=1
            with p.open(newline='') as fh:
                rdr=csv.DictReader(fh); policies=[c[4:] for c in rdr.fieldnames if c.startswith('sel_')]
                assert len(policies)==11 and 'logistic_disjoint' in policies
                for i,r in enumerate(rdr):
                    assert int(r['row'])==i and r['label'] in ('A','D','?')
                    w=int(r['capacity_tenth']); assert w>0
                    # Synthetic anonymous row identifier -- not a source plant identifier.
                    a.writerow([b,h,i+1,'anon',f'{w//10}.{w%10}',r['label']])
                    for policy in policies:
                        sel=r['sel_'+policy]; assert sel in ('0','1')
                        s.writerow([b,h,i+1,'anon',policy,'True' if sel=='1' else 'False',r['prob_disjoint'] if policy=='logistic_disjoint' else ''])
                    count+=1
    assert cases==8 and count==5694,(cases,count)
    (out/'results/R10_model_contrasts.csv').write_bytes((src/'reference_contrasts.csv').read_bytes())
    print(f'Prepared {count} anonymous rows across {cases} cohorts; synthetic identifiers only.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=Path(__file__).resolve().parents[1]/'data/eia_r12');p.add_argument('--out',type=Path,required=True);args=p.parse_args();prepare(args.data,args.out)
