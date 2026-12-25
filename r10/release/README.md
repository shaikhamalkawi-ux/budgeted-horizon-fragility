# R10 — Evidence-Gated Capacity Review
Author-review candidate, 26 December 2026 (UAE). R09 remains intact. This is a research release, not a published article. Main PDF and separate supplement, and Overleaf-ready sources, accompany the private Drive package. The proposed title is *Evidence-Gated Capacity Review under Incomplete Commissioning Records: Sharp Certificates and Multi-Source Historical Audit*.

## Main findings
- R09 13 overlapping generator-horizon cases: 9,061 occurrences; 446 unresolved. Only 8 mature cases in new model comparisons. R09 data, rankings and prior results are frozen; no unchanged R09 experiment was rerun.
- 88 policy-window results, 880 ordered contrasts, 16 ideal evidence-budget comparisons; 240 fresh exhaustive mathematical instances / 1,200 checks, and 1,242 independently recomputed aggregate checks. These are numerical checks, not 1,242 independent empirical observations.
- Random forest vs logistic: 7/8 positive sharp contrasts; IHFI-I vs logistic 3/8. No universal dominance: all 16 plant-bootstrap intervals include zero. The forest scores worse in mean Brier/AUC than logistic.
- EIA-923 and EPA give positive within-window activity in 11 unresolved and 12 annual-registry-not-commissioned occurrences; no new actual COD adjudication. Do not interpret these as commercial operation or absence as nonoperation.
- ERCOT normalized mirror, Berkeley Lab 2026 latest-only records, matched survivors, and older IEA/hydrogen/GEM panels have separate targets and units. No pooling, causal or emission claims.
- Equal-cost perfect evidence-revelation can reduce paired width by top absolute coefficients; observed evidence may not resolve these labels. Audit budget distinct from ex ante review budget.

## Reproduction
From a dedicated directory with the following layout:
```
input/                   # hash-matched original inputs (private)
work/r09/                # exact extracted R09 package
work/intake/             # exact extracted intake ZIP
release/code/
release/results/
release/private/         # created; do not publish
release/app/
release/latex/
release/provenance/
```
Python 3.12. Install requirements from release/requirements.txt. Extract the two frozen ZIPs from private package provenance/frozen_inputs into work/r09 and work/intake; put copies as input/r09.zip and input/intake.zip. Other entries in the input hash manifest are stored in the private research Drive source folder. Rename to the exact manifest names (see source-to-local map in private provenance). All inputs must match the SHA-256 before running; if an archive later changes, record a new replication. With access to the private archives, run from the root:
```sh
sha256sum -c release/provenance/R10_input_sha256.txt
python release/code/run_r10.py
python release/code/transfer_context_r10.py
python release/code/verify_r10_new_math.py
python release/code/verify_empirical_r10.py
python release/code/build_app_r10.py
node release/app/test-evidence.js
python release/code/make_r10_tables.py
```
The first two commands are new R10 experiments only. The historical frozen outputs are retained in the private release. The last table builder regenerates numerical tables/figure; final main/supplement TeX includes table rows inlined for compilation stability. To rebuild PDFs use main.tex and supplement.tex as separate Overleaf main documents (IEEEtran, embedded figure). 
Public GitHub contains original software, protocol, aggregate tables and browser code only. It does not redistribute original third-party raw workbooks, private linked rows or author-review manuscripts. R09 LICENSE/CITATION remain applicable to original code; source licenses apply to inputs. No software DOI is assigned.
