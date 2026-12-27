"""Generate tiny synthetic Excel fixtures to check value-only .xlsx import."""
import argparse
from pathlib import Path
from openpyxl import Workbook
import xlsxwriter
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
d=args.out;d.mkdir(parents=True,exist_ok=True)
values=[['coefficient','cost','probability','label'],[1.005,2,None,'?'],[-9,3,0.2,1]]
w=Workbook();s=w.active
for v in values:s.append(v)
w.save(d/'inline.xlsx')
w=xlsxwriter.Workbook(d/'shared.xlsx');s=w.add_worksheet()
for i,row in enumerate(values):
    for j,x in enumerate(row):
        if x is not None:s.write(i,j,x)
w.close()
w=Workbook();s=w.active
for v in values:s.append(v)
s['A2']='=1+1';w.save(d/'formula.xlsx')
