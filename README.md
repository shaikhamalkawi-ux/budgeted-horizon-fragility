# Budgeted Horizon-Capacity Fragility (BHF)
Exact conditional certificates for capacity planning under bounded revisions of declared years. The framework is not a physical-delay forecast. See the [published precursor](https://doi.org/10.3390/gases6040058), [interactive calculator](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/) and [empirical inputs and provenance](data/README.md).
 
## Reproduction
Python 3.12 and dependencies in requirements.txt. The three exact original analytical CSVs are included (5,115 records before exclusions). Every empirical calculation checks their SHA-256 before loading; ambiguous or altered inputs fail closed. For CCUS the two factual source projections reconstruct the published matched cohort byte-for-byte.
```sh
pip install -r requirements.txt
(cd data && sha256sum -c SHA256SUMS)
python verify_source_ccus.py --data data
python run.py --data data
python audit.py --data data
python experiment_r03.py --data data
python plot_r03.py --data data
python experiment_r04.py --data data
python plot_r04.py
python experiment_r06.py --data data
cd toolkit
python -m unittest -v test_toolkit.py test_r04.py
python verify_browser.py
```
The R06 set-level extension computes exact residual loss after a specified set of exclusions, disjoint severe-coalition lower witnesses and verified blocker upper bounds. It compares four policies; equality of bounds proves a minimum, otherwise it reports an interval or no attained upper bound within ten exclusions. Result files in results/ include exact fingerprints, numerical tables, witness sets and test counts; runtime is machine-dependent. The browser calculator handles one view, not the set-level search or joint MILP; the empirical replay uses the Python toolkit.

## Citation, licenses and scope
See CITATION.cff for original software attribution, CC0-1.0 (only original software and synthetic examples). No software DOI is claimed. Data rights and citation instructions are separate in data/README.md. Third-party original XLSX workbooks are not republished; source provenance is retained. The conference manuscript remains an author-review candidate, not submitted/published. This repository does not claim that a mathematical no-crossing constraint causes physical delivery.

## R07 — calendar precision
The new EIA-860M study tests the calendar-coarsening theorem directly on three historical Planned inventories (5,847 snapshot-row occurrences). No future matching is required for the main snapshot profiles. See [EIA evidence explorer and local CSV calendar calculator](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/calendar.html).
```sh
python experiment_r07.py --data data
python plot_r07.py
node docs/test-calendar.js
# Optional: independently extract factual projections from hash-matched raw EIA XLSX files:
python build_eia_projections.py --raw /path/to/archives
```
The nine envelopes, critical thresholds, all/some-completion flags and observed-budget containment are in results/R07_*. The normalized budget is record-years per incumbent; computation uses integer record-months. Unknown months are independently completed; month histograms constrain permutations within years or year/technology. All/some membership uses an absolute target attainable in every completion. No prospective or physical-delay claim is made.
