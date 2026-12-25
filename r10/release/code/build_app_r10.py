from pathlib import Path
import pandas as pd,json
r=Path(__file__).resolve().parents[1];o=r/'results'
fs={'models':'R10_model_metrics.csv','contrasts':'R10_model_contrasts.csv','audit':'R10_evidence_budget.csv','activity':'R10_activity_summary.csv','external':'R10_external_comparisons.csv','old':'R10_old_domain_transfer.csv'}
cols={
'models':'baseline horizon policy K capture_MW',
'contrasts':'baseline horizon policy ref delta_MW lo_MW hi_MW',
'audit':'baseline horizon policy ref unknown_n Q width_MW best_reduction_MW size_reduction_MW random_mean_reduction_MW info_available_best',
'activity':'baseline horizon outcome n gen_within_n epa_within_n union_activity_n',
'external':'source baseline horizon policy n unknown capture_MW delta_size_MW lo_MW hi_MW',
'old':'source baseline horizon unit n unknown ratio_capture delta_ratio_size lo hi'}
d={k:json.loads(pd.read_csv(o/f)[cols[k].split()].to_json(orient='records')) for k,f in fs.items()}
d['external']=[r for r in d['external'] if r['policy']=='ratio']
(r/'app/r10_data.js').write_text('window.R10_DATA='+json.dumps(d,separators=(',',':'),ensure_ascii=True)+';\n')
print('public aggregate rows', {k:len(v) for k,v in d.items()})
