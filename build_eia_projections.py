"""Extract the necessary factual fields from three hash-pinned official EIA workbooks."""
import argparse,csv,hashlib,collections,json
from pathlib import Path
from decimal import Decimal
from openpyxl import load_workbook
FILES={
'dec24':('december_generator2024.xlsx','22c742b72fd7709d4632a92074fa968cc5a728b9c8f0cbc82959b327e0eba8e7'),
'jun25':('june_generator2025.xlsx','f4e91810d2cfe8c94c94b6d94bfd524f1a00d7881e870dd1f0d4a833a8e0dbfe'),
'dec25':('december_generator2025.xlsx','1264f1c37cf51ef41319067c4c0915f951535851df93c97d02e2e823e337ea2b')}
COLS=['Plant ID','Generator ID','Plant Name','Plant State','Technology','Status','Planned Operation Month','Planned Operation Year','Nameplate Capacity (MW)','Net Summer Capacity (MW)']
def read(xlsx,h):
    if hashlib.sha256(xlsx.read_bytes()).hexdigest()!=h: raise ValueError(f'Fingerprint mismatch for {xlsx.name}')
    w=load_workbook(xlsx,read_only=True,data_only=True);s=w['Planned'];it=s.values
    next(it);next(it);header=next(it);idx=[header.index(c) for c in COLS]
    rows=[]
    for row in it:
        if row[2] is None or row[10] is None:continue
        try:p=int(row[2])
        except (ValueError,TypeError): continue
        if p<=0:continue
        vals=[row[i] for i in idx];vals[0]=p;vals[1]=str(vals[1]).strip()
        rows.append(vals)
    w.close();return rows
def main():
    a=argparse.ArgumentParser();a.add_argument('--raw',type=Path,required=True);a.add_argument('--out',type=Path,default=Path('data/source_eia'));v=a.parse_args();v.out.mkdir(parents=True,exist_ok=True)
    for k,(fn,h) in FILES.items():
        rows=read(v.raw/fn,h);p=v.out/f'EIA_{k}_Planned_factual_fields.csv'
        with p.open('w',newline='',encoding='utf-8') as f:
            wr=csv.writer(f);wr.writerow(COLS);wr.writerows(rows)
        print(k,len(rows),hashlib.sha256(p.read_bytes()).hexdigest(),p)
if __name__=='__main__':main()
