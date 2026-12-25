"""Compact public aggregate-only view; no unit identifiers."""
import json
from pathlib import Path
import pandas as pd
Q=Path(__file__).resolve().parent
s=pd.read_csv(Q/'results/R09_cohort_summary.csv')
m=pd.read_csv(Q/'results/R09_policy_metrics.csv')
s=s[s.cohort=='primary'];m=m[m.cohort=='primary']
fields=['baseline','horizon','records','plants','capacity_MW','definite_late_MW','unknown_MW','group_conflict_plants','learned_B','train_years','calibration_fallback']
cols=['baseline','horizon','budget_mode','B','K_mode','K','policy','captured_definite_MW','captured_upper_MW','capture_fraction_lower','capture_fraction_upper','strongest_observed_baseline','delta_best_MW','delta_best_lo_MW','delta_best_hi_MW']
data={'release':'R09','cohorts':json.loads(s[fields].to_json(orient='records',double_precision=8)),
'policies':json.loads(m[cols].to_json(orient='values',double_precision=8)), 'columns':cols}
(Q/'docs/r09_results.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
m[(m.budget_mode=='learned')&(m.K_mode=='pct10')].to_csv(Q/'results/R09_primary_policy_metrics.csv',index=False)
