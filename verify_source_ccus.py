"""Rebuild frozen CCUS cohort from public factual projections (not full workbooks)."""
import csv, io, hashlib, argparse
from collections import Counter
from pathlib import Path
EXPECTED = '2301cc52fdd2e90f25e2bfdc4e74afdf96401e02788eff8429e360ed49993f60'
def unique(rows):
    counts = Counter(r['ID'] for r in rows)
    return {r['ID']:r for r in rows if counts[r['ID']]==1}
def num(x):
    try: return float(x)
    except (ValueError,TypeError): return None
def rebuild(data):
    maps={}
    for y in (2025,2026):
        with (data/'source_ccus'/f'IEA_CCUS_{y}_factual_fields.csv').open(encoding='utf-8',newline='') as f:
            maps[y]=unique(list(csv.DictReader(f)))
    out=io.StringIO(newline='')
    w=csv.writer(out)
    w.writerow(['ID','Project_name_2025','Status','Project_type_2025','Operation_2025','Operation_2026','Revision_years','IEA_est_capacity_2025'])
    for i in sorted(maps[2025].keys() & maps[2026].keys(),key=int):
        a,b=maps[2025][i],maps[2026][i]
        s=a['Status'].strip()
        if s not in {'Planned','Under construction'} or s!=b['Status'].strip(): continue
        x,y=num(a['Operation']),num(b['Operation'])
        if x is None or y is None: continue
        w.writerow([i,a['Project name'],s,a['Project type'],a['Operation'],b['Operation'],y-x,a['IEA estimated capacity (Mt CO2/yr)']])
    return out.getvalue().encode('utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--data',type=Path,default=Path('data')); a=p.parse_args()
    generated=rebuild(a.data)
    original=(a.data/'expanded_pairwise_2025_2026.csv').read_bytes()
    assert generated == original, 'Rebuilt cohort differs from frozen analytical input'
    assert hashlib.sha256(generated).hexdigest()==EXPECTED, 'Unexpected input fingerprint'
    print('PASS: 461 records, byte-identical cohort', EXPECTED)
