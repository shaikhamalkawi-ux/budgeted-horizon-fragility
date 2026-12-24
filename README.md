# Budgeted Horizon-Capacity Fragility (BHF) Toolkit

Exact conditional stress certificates for infrastructure capacity planning. This repository accompanies the conference manuscript *Budgeted Horizon-Capacity Fragility: Exact Certificates for Infrastructure Capacity Planning* (author-review version, not yet published).

**Interactive calculator:** https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/

## Reproduce the synthetic example

Python 3.10+, NumPy; no network calls in the toolkit.

```bash
pip install numpy
cd toolkit
python -m unittest -v test_toolkit.py test_r04.py
python verify_browser.py  # requires Node.js; exact cross-implementation tests
python -m bhf_toolkit example.csv --horizon 2030 --beta 0.5 --severity 0.95 --group-column group --split-factor 5 --output demo_results
```

Input CSV columns: unique nonempty `record_id`, strictly positive decimal `capacity`, integer `planned_year`, optional `group`. Use one capacity unit. Only incumbent records (year ≤ horizon) enter the scenario. Outputs: exact rational summary, loss profile, record certificates and uniform split certificate. The browser app is a single-view, uncapped calculator; it does not implement shared-record two-view MILP. It processes local CSVs entirely on the device, with explicit resource limits.

## Research replay

The scripts in the root reproduce the research experiments with the derived datasets of the earlier published Gases study. Install the pinned dependencies in requirements.txt; supply the original derived CSVs independently, matching `results/input_sha256.json`. No raw third-party input or record-level output is redistributed.

```bash
pip install -r requirements.txt
python run.py --data /path/to/Gases_derived_data
python audit.py --data /path/to/Gases_derived_data
python experiment_r03.py --data /path/to/Gases_derived_data
python plot_r03.py --data /path/to/Gases_derived_data
python experiment_r04.py --data /path/to/Gases_derived_data
python plot_r04.py
```

The synthetic benchmark and tests do not require those files. BHF concerns conditional reported-year revisions with fixed capacity and cohort, not physical delays or probabilities. Global and stratified pairing bounds preserve the stated marginals; uniform splitting is a hypothetical resolution test, not a claim about project divisibility.

## Citation and rights

Software metadata: `CITATION.cff`. Related published study: [Quantifying 2030 Carbon Capture and Storage Capacity Across Database Releases](https://doi.org/10.3390/gases6040058). Cite the conference manuscript once published. No DOI is claimed for this software. Original code and invented synthetic examples are provided under CC0-1.0; external data retain their own terms. IEA data are attributed in the research manuscript; the independent adaptation is not endorsed by the IEA or its Member countries.
