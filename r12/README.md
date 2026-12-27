# Cost-to-Certainty — Decision Certification Benchmark (R12)

**Public reproducibility update (v0.13.0):** the exact frozen numerical R12 benchmark can now be reproduced without the private linked source archive. See [public toolkit and replay instructions](../ctc-v0.13.0/README.md), [public numerical fixture](../ctc-v0.13.0/data/eia_r12/README.md) and [archived R12 calculator](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/certification-r12.html). The original below describes the historical private path; source linkage/model refitting still needs its inputs. All ten downstream files matched byte-for-byte.
Research software for fixed additive comparisons with binary outcomes and incomplete outcome evidence. Companion to the conference manuscript *Cost-to-Certainty: Failure-Robust Decision Certification for Energy Capacity Planning* (author-review manuscript, not represented as published).
 
**Worked examples:** [Three real historical cases and step-by-step guide](../docs/R12_REAL_EXAMPLES.md). The examples replay existing aggregate results and distinguish recorded bounds from hypothetical practice; no new outcome evidence.  
**Live calculator:** https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/certification.html  
**Previous width-audit calculator:** https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/robust.html  
**Cite this software** using [CITATION.cff](CITATION.cff). The previous research and software remain in R11 and earlier releases.

## Reuse the mathematics on your own data
For a signed contrast, use integer units (e.g. tenths of MW), signed coefficients a, and labels 0/1/-1 (unknown). From Python in this directory:
```python
import sys
sys.path.insert(0, "code")
from decision_certification import interval, directional, robust_sign, oracle_cost
import numpy as np
a = np.array([50, -30, 20]) # integer example
print(interval(a, [-1,-1,-1])) # (-30,70)
# Retrospectively known responses; do not use these for prospective query ranking.
gp, gm = directional(a, [1,0,1])
print(oracle_cost(-30, 70, gp, gm, np.array([3,2,4]), 1))
```
Use strict sign (positive lower endpoint, negative upper endpoint); an interval containing zero does not establish a strict winner. Successful audits must reveal correct labels. Inconclusive attempts still cost resources. The cost-to-certainty hindsight calculation uses known masked responses and is not an implementable prediction. The threshold robust knapsack is a specialization of Bertsimas & Sim (2003), DOI 10.1007/s10107-003-0396-4. Active evaluation comparisons are motivated by Kossen et al. (2021) PMLR 139:5753–5763 and Hara et al. (2024) DOI 10.1007/s10994-024-06603-1; the variance proxy is not a reproduction of their estimators. Partial identification literature includes Manski (2003) and Polo et al. (2024), DOI 10.52202/079017-4309.

## Aggregate benchmark
- `results/R12_mask_summary.csv`: four mask mechanism/fraction groups, 17,600 pair-mask replays and 10,373 initially uncertified positive-width cases.
- `results/R12_cost_to_certainty.csv`: grouped prefix counts, first robust and realized costs, censoring via certified counts; fractions are of full masked-record cost, median costs conditional on eventual certification.
- `results/R12_batch_certification.csv`: fixed-budget exact width batch and fixed-prefix baselines under the same budget.
- `results/R12_pooled_prefix.csv`, `R12_pooled_batch.csv`, `R12_paired_oracle_gap.csv`: pooled summaries (not independent samples) and paired hindsight cost gaps.
- `results/R12_QA.json`, `results/synthetic_QA.json`: execution and independently enumerated synthetic QA.
- `PROTOCOL_R12.md`: locked design. Known registry labels were hidden at 10%/25%, uniform and MW-weighted, 10 repetitions; permanently missing outcomes remain unresolved. All five fixed priority orders see identical candidate pools and costs. The live calculator optionally re-prioritizes after each response; that interactive strategy is not evaluated as the fixed-order benchmark. Costs are scenario integers (2–4); failure cap and first-f failure replay are modeled, not measured. No missing labels were reclassified.
- Robust prefix rate = number for which every subset of at most f inconclusive attempts still leaves the same strict sign. Realized prefix rate = number for which first f attempts fail and subsequent attempts reveal correct masked outcomes. The oracle uses true masked labels only retrospectively. Exact-width batch has no nested cost-to-certainty path; no median given. The aggregate CSVs contain no generator keys, selected records, or raw source rows.

## Reproduction
```sh
python -m pip install -r requirements.txt
python code/test_decision_certification.py
python code/run_r12.py --r11 /authorized/path/to/frozen/R11 --out ./replay
```
To regenerate pooled summaries from the authorized replay, run `python code/summarize_r12.py --results ./replay --aggregate-private`. To redraw the public benchmark figure from the public grouped summaries without private data, install matplotlib and run `python code/summarize_r12.py --results results --figure certification.pdf`.
The empirical replay needs the authorized private R11 linked outcome and policy selection ledgers and frozen model contrasts. Obtain from the research team under source restrictions; neither linked rows nor licensed third-party archives are published. Synthetic exhaustive verification runs independently of those files. Run `node code/test_app_node.js ../docs/certification.html` from this release directory in the repository (or use the appropriate path to the app). 
Original code and our aggregate outputs are released under the repository CC0 terms; third-party source licenses and attribution are unaffected. See [R11 evidence gates](../r11/release/REPRODUCIBILITY_NOTES.md). No original third-party workbooks, private identifiers or submission manuscript are published.

**Usability update:** the live app adds one previously undecided R12 masked-label replay, local editable table and CSV/.xlsx input, and a printable/exportable report. See [guide](../docs/R12_REAL_EXAMPLES.md). All original empirical aggregate results remain unchanged.
