"""Rebuild selected factual GEM projection from exact archived workbook.
No TransitionZero-linked rows or incompatible/unknown capacity rating released.
"""
import argparse,csv,hashlib,json,collections
from pathlib import Path
from decimal import Decimal, InvalidOperation
import openpyxl
SHA='99f44fd162faff436cbc7c1edf7a8a486c4e32746a9786778362ca4688d39959'
COLS=['Country/Area','Capacity (MW)','Capacity Rating','Technology Type','Status','Start year','GEM location ID','GEM phase ID','Other IDs (unit/phase)']
STATES={'announced','pre-construction','construction'}
def project(rows,out):
    count=collections.Counter(); selected=[]
    for r in rows:
        count['raw_utility_rows']+=1
        if r['Status'] not in STATES: continue
        count['active_development']+=1
        if 'TZ' in str(r['Other IDs (unit/phase)'] or '').upper(): 
            count['excluded_TZ_marker']+=1;continue
        if r['Capacity Rating']!='MWac': count['excluded_non_MWac']+=1;continue
        if r['Technology Type']!='PV': count['excluded_non_PV']+=1;continue
        try:
            w=Decimal(str(r['Capacity (MW)'])); assert w.is_finite() and w>0
        except (InvalidOperation,AssertionError): count['excluded_capacity']+=1;continue
        try:
            y=Decimal(str(r['Start year'])); assert y.is_finite() and y==int(y) and 2026<=int(y)<=2100
        except (InvalidOperation,AssertionError,ValueError): count['excluded_date_missing_or_outside_2026_2100']+=1;continue
        if not r['GEM location ID'] or not r['GEM phase ID'] or not r['Country/Area']:
            count['excluded_identity']+=1;continue
        selected.append([str(r['GEM phase ID']),str(r['GEM location ID']),str(r['Country/Area']),str(r['Status']),int(y),format(w,'f')])
    dup=collections.Counter(x[0] for x in selected)
    count['excluded_duplicate_phase_rows']=sum(v for v in dup.values() if v>1)
    selected=sorted(x for x in selected if dup[x[0]]==1)
    count['selected']=len(selected);count['selected_locations']=len(set(x[1] for x in selected));count['selected_countries']=len(set(x[2] for x in selected))
    out.mkdir(parents=True,exist_ok=True)
    p=out/'GEM_solar_feb2026_MWac_PV.csv'
    with p.open('w',newline='',encoding='utf-8') as f:
        wr=csv.writer(f,lineterminator='\n');wr.writerow(['phase_id','location_id','country','status','year','capacity_MWac']);wr.writerows(selected)
    (out/'GEM_projection_audit.json').write_text(json.dumps({'raw_sha256':SHA,'projection_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'filter_counts':dict(count),'status_counts':dict(collections.Counter(x[3] for x in selected))},indent=2)+'\n')
    print(count)
def main(raw,out):
    assert hashlib.sha256(raw.read_bytes()).hexdigest()==SHA,'raw workbook hash mismatch'
    w=openpyxl.load_workbook(raw,read_only=True,data_only=True)
    it=w['Utility-Scale (1 MW+)'].values; h=next(it); ix=[h.index(k) for k in COLS]
    project((dict(zip(COLS,[row[i] for i in ix])) for row in it),out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('data/source_gem'));a=p.parse_args();main(a.raw,a.out)
