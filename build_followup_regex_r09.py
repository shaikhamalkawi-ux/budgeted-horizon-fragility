"""Frozen vintage linker. All results use baseline MW, not outcome MW."""
import argparse,collections,csv,hashlib,io,json,re,zipfile
from pathlib import Path
from decimal import Decimal,InvalidOperation
from concurrent.futures import ProcessPoolExecutor
import openpyxl
from regex_xlsx_r09 import Workbook
Q=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(x): return str(x).strip() if x is not None else ''
def integer(x):
    try:
        d=Decimal(norm(x))
        return int(d) if d.is_finite() and d==int(d) else None
    except (InvalidOperation,ValueError,OverflowError): return None
def date(y,m):
    y,m=integer(y),integer(m)
    return y*12+m-1 if y and 1900<=y<=2100 and m and 1<=m<=12 else None
def gen(x):
    # do not invent or strip leading zeros; numeric cell is an ambiguous identity.
    return x.strip() if isinstance(x,str) and x.strip() else None
def cap(x):
    try:
        d=Decimal(norm(x))
        return str(d) if d.is_finite() and d>0 else ''
    except InvalidOperation:return ''
def load_rows(ws,pcol,scol,mcol,ycol):
    idx=None; rows=[]; counts=collections.Counter()
    for j,row in enumerate(ws.values,1):
        if idx is None:
            if pcol in row and 'Generator ID' in row:
                idx={str(x):i for i,x in enumerate(row) if x is not None}
            if j>7 and idx is None:raise ValueError(f'header not found {ws.title}')
            continue
        def get(x):return row[idx[x]] if x in idx and idx[x]<len(row) else None
        p=integer(get(pcol)); g=gen(get('Generator ID'))
        if p is None or p<=0:
            if get(pcol) is not None and norm(get(pcol)):counts['invalid_plant']+=1
            continue
        counts['rows_with_plant']+=1
        if not g:
            counts['missing_or_nontext_generator_id']+=1;continue
        status=norm(get('Status')); mm=date(get(ycol),get(mcol))
        rows.append({'plant_id':p,'generator_id':g,'state':norm(get(scol)),'technology':norm(get('Technology')),
                     'capacity':cap(get('Nameplate Capacity (MW)')),'date':mm,'status':status,
                     'tab':ws.title,'row':j})
        counts['text_key_rows']+=1;counts['status_'+status]+=1
    assert idx is not None
    return rows,dict(counts)
def fast_rows(w,t,pcol,scol,mcol,ycol):
    fields={pcol,'Generator ID',scol,'Technology','Nameplate Capacity (MW)',mcol,ycol,'Status'}
    out=[];counts=collections.Counter()
    for j,d in w.selected(t,{pcol,'Generator ID'},fields):
        p=integer(d.get(pcol));g=gen(d.get('Generator ID'))
        if p is None or p<=0:
            if d.get(pcol) is not None and norm(d.get(pcol)):counts['invalid_plant']+=1
            continue
        counts['rows_with_plant']+=1
        if not g:counts['missing_or_nontext_generator_id']+=1;continue
        st=norm(d.get('Status'))
        out.append({'plant_id':p,'generator_id':g,'state':norm(d.get(scol)),'technology':norm(d.get('Technology')),
            'capacity':cap(d.get('Nameplate Capacity (MW)')),'date':date(d.get(ycol),d.get(mcol)),'status':st,'tab':t,'row':j})
        counts['text_key_rows']+=1;counts['status_'+st]+=1
    return out,dict(counts)
def monthly(args):
    year,p=args
    w=Workbook(p);out={};ct={}
    for t in ('Planned','Operating','Retired','Canceled or Postponed'):
        m,y=('Planned Operation Month','Planned Operation Year') if t=='Planned' else ('Operating Month','Operating Year')
        out[t],ct[t]=fast_rows(w,t,'Plant ID','Plant State',m,y)
    w.close();print('parsed monthly',year,flush=True)
    return year,out,ct
def annual(args):
    year,p=args
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        a=[n for n in z.namelist() if '3_1_' in n and n.endswith('.xlsx')];assert len(a)==1
        w=Workbook(io.BytesIO(z.read(a[0])));out={};ct={}
        for t in ('Operable','Proposed','Retired and Canceled'):
            m,y=('Current Month','Current Year') if t=='Proposed' else ('Operating Month','Operating Year')
            out[t],ct[t]=fast_rows(w,t,'Plant Code','State',m,y)
        w.close();print('parsed annual',year,flush=True)
    return year,out,ct
def key(r):return (r['plant_id'],r['generator_id'])
def idx(tabs):
    d=collections.defaultdict(list)
    for t,rr in tabs.items():
        for r in rr:d[key(r)].append(r)
    return d
def classify(rr,b,base,H,annual=True,strict=True):
    if not rr:return '?','missing_key',None
    if len(rr)!=1:return '?','duplicate_endpoint_key',None
    r=rr[0]
    if not b['state'] or b['state']!=r['state']:return '?','state_conflict',r
    if strict and (not b['technology'] or b['technology']!=r['technology']):return '?','technology_conflict',r
    t=r['tab']; s=r['status'];d=r['date']
    if t in ('Planned','Proposed'):return 'D','still_proposed',r
    if t=='Canceled or Postponed':return 'D','canceled_or_postponed',r
    if t=='Retired and Canceled' and s in ('CN','IP'): # Official EIA-860 instructions Table 6: canceled / indefinitely postponed
        if s=='CN' and d is None:return 'D','canceled',r
        if s=='IP' and d is None:return 'D','indefinitely_postponed',r
        return '?','retired_canceled_status_or_date_conflict',r
    if t=='Retired and Canceled' and s!='RE':return '?','unrecognized_retired_canceled_status',r
    if t in ('Operable','Operating','Retired','Retired and Canceled'):
        if d is None:return '?','missing_actual_date',r
        if d<=base:return '?','actual_at_or_before_baseline',r
        if d>H:return '?','actual_after_endpoint_in_operable_tab',r
        return 'A','commissioned',r
    return '?','unrecognized_status',r
def writecsv(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        z=csv.DictWriter(f,fieldnames=list(rows[0]));z.writeheader();z.writerows(rows)
def main(raw,manifest,out,workers=4):
    out.mkdir(parents=True,exist_ok=True)
    spec=json.loads(manifest.read_text()); paths={}
    for x in spec:
        p=raw/x['local_path'];assert p.is_file() and sha(p)==x['sha256'],(p,'missing or different hash')
        paths[(x['type'],x['year'])]=p
    jobsM=[(y,p) for (t,y),p in paths.items() if t=='monthly']
    jobsA=[(y,p) for (t,y),p in paths.items() if t=='annual']
    with ProcessPoolExecutor(max_workers=workers) as exe:
        mr=list(exe.map(monthly,jobsM));ar=list(exe.map(annual,jobsA))
    M={y:r for y,r,_ in mr};A={y:r for y,r,_ in ar}
    counts={'monthly':{y:c for y,_,c in mr},'annual':{y:c for y,_,c in ar}}
    print('All workbooks parsed',flush=True)
    ai={y:idx(t) for y,t in A.items()};mi={y:idx(t) for y,t in M.items()}
    # Audit status before interpreting labels.
    for y,t in A.items():
        print('ANNUAL',y,{k:dict(collections.Counter(x['status'] for x in v)) for k,v in t.items()},flush=True)
    seen=set();rows=[];admit=[];amb=[];cross=[]
    for year in sorted(M):
        if year>2024:continue
        base=year*12+11
        plen=M[year]['Planned']; kp=collections.Counter(key(r) for r in plen)
        allkeys=set(kp)
        for horizon in [12,24]:
            endyear=year+horizon//12
            if endyear not in ai:continue
            H=endyear*12+11
            ann=ai[endyear];mon=mi.get(endyear,{})
            byplant=collections.defaultdict(list)
            for kk,items in ann.items():
                for x in items:byplant[x['plant_id']].append(x)
            ct=collections.Counter()
            for b in plen:
                ct['text_key_rows']+=1
                k=key(b)
                if kp[k]!=1:ct['excluded_duplicate_key']+=1;continue
                if len(mi[year][k])!=1:ct['excluded_conflicting_baseline_tabs']+=1;continue
                if not b['capacity']:ct['excluded_invalid_capacity']+=1;continue
                p=b['date']
                if p is None:ct['excluded_invalid_planned_date']+=1;continue
                if p<=base:ct['excluded_stale']+=1;continue
                if p>H:ct['excluded_beyond_horizon']+=1;continue
                if not b['state'] or not b['technology']:ct['excluded_missing_state_technology']+=1;continue
                ct['admitted_jan']+=1
                march=(p>=base+3);ct['admitted_march']+=int(march)
                outcome,reason,r=classify(ann.get(k,[]),b,base,H)
                loose,_,_=classify(ann.get(k,[]),b,base,H,strict=False)
                # The monthly endpoint is corroboration from the same reporting system, not external physical validation.
                mo,mreason,mr1=classify(mon.get(k,[]),b,base,H,annual=False) if mon else ('?','no_endpoint_monthly_file',None)
                ct['outcome_'+outcome]+=1;ct['reason_'+reason]+=1
                if mon:cross.append({'year':year,'horizon':horizon,'plant_id':k[0],'generator_id':k[1],'annual_outcome':outcome,'monthly_outcome':mo,'annual_reason':reason,'monthly_reason':mreason,'actual_month_equal':int(r is not None and mr1 is not None and r['date'] is not None and r['date']==mr1['date']),'capacity_MW':b['capacity'],'primary':int(march)})
                new='left_censored' if year==min(M) else ('recurring' if k in seen else 'first_seen')
                row={'baseline_year':year,'horizon_months':horizon,'endpoint_year':endyear,'plant_id':k[0],'generator_id':k[1],
                     'state':b['state'],'technology':b['technology'],'baseline_status':b['status'],'baseline_sheet_row':b['row'],
                     'planned_year':p//12,'planned_month':p%12+1,'capacity_MW':b['capacity'],'crossing_months':H-p+1,
                     'primary_march':int(march),'first_seen_status':new,'outcome':outcome,'reason':reason,'loose_technology_outcome':loose,
                     'endpoint_sheet':r['tab'] if r else '','endpoint_sheet_row':r['row'] if r else '',
                     'endpoint_status':r['status'] if r else '', 'endpoint_technology':r['technology'] if r else '',
                     'endpoint_date_year':r['date']//12 if r and r['date'] is not None else '',
                     'endpoint_date_month':r['date']%12+1 if r and r['date'] is not None else '',
                     'actual_date_year':r['date']//12 if outcome=='A' else '',
                     'actual_date_month':r['date']%12+1 if outcome=='A' else '',
                     'monthly_outcome':mo,'monthly_reason':mreason}
                rows.append(row)
                if outcome=='?':
                    options=[x for x in byplant[k[0]] if x['state']==b['state'] and x['technology']==b['technology'] and key(x)!=k]
                    samecap=[x for x in options if x['capacity'] and Decimal(x['capacity'])==Decimal(b['capacity'])]
                    cand=';'.join(f"{x['generator_id']}:{x['tab']}:{x['row']}" for x in samecap[:20])
                    amb.append({'baseline_year':year,'horizon_months':horizon,'plant_id':k[0],'generator_id':k[1],
                                'capacity_MW':b['capacity'],'reason':reason,'same_plant_state_technology_candidates':len(options),
                                'same_capacity_candidates':len(samecap),'same_capacity_candidate_keys':cand,
                                'resolution':'unresolved; no authoritative ID crosswalk; no automatic substitution'})
            admit.append({'baseline_year':year,'horizon_months':horizon,'endpoint_year':endyear,**dict(ct)})
        seen.update(allkeys)
    writecsv(out/'R09_followup_records.csv',rows)
    # admission counters have variable categories by vintage; pad to union.
    keys=list(dict.fromkeys(k for r in admit for k in r))
    writecsv(out/'R09_admission.csv',[{k:r.get(k,0) for k in keys} for r in admit])
    writecsv(out/'R09_identity_audit.csv',amb)
    writecsv(out/'R09_monthly_crosscheck.csv',cross)
    (out/'R09_source_counts.json').write_text(json.dumps(counts,indent=2,sort_keys=True)+'\n')
    print('LINKED',len(rows),'ambiguous',len(amb),'monthly crosschecks',len(cross),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path,required=True);ap.add_argument('--manifest',type=Path,default=Q/'data/source_followup/R09_source_manifest.json');ap.add_argument('--out',type=Path,default=Q/'private_followup');ap.add_argument('--workers',type=int,default=4);v=ap.parse_args();main(v.raw,v.manifest,v.out,v.workers)
