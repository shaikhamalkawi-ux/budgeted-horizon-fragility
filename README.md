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

## R08 — baseline admission and common-shift restriction
The R08 author-review release extends the exact envelope using a common displacement for all incumbent records in each group. The group charge is its incumbent size times its shift, measured in the same record-slot units as independent BHF. Thus the restricted envelope cannot exceed the independent envelope; a maximum-group-size lower certificate and exact multiple-choice recurrence are provided. Group identity is not a causal dependency model.

- Original CCUS 2025/2026 source projections are evaluated without later-status eligibility, alongside the earlier matched cohort and a nonstale sensitivity.
- Three EIA-860M snapshots use exact month fields and plant ID groups.
- Global Energy Monitor February 2026 Global Solar Power Tracker supplies an external solar registry: 1,110 eligible PV phases, explicit MWac, known start year, 38 countries. No TransitionZero-linked records republished. The sample is selective; no global total claimed.
- [R08 evidence explorer and grouped calculator](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/grouped.html).

Run at repository root:
    python experiment_r08.py --data data
    python plot_r08.py
    node docs/test-grouped.js

For raw GEM extraction (optional, from the exact archived file; SHA-256 required):
    python build_gem_r08.py --raw /path/to/Global-Solar-Power-Tracker-February-2026.xlsx
The experiment uses the checked-in factual projections, not a download of today's release. Full source attribution and selection counts remain in data/README.md and data/source_gem/GEM_projection_audit.json. All 120 group metrics and 200 CCUS admission metrics are in results/R08_*. Earlier outputs remain retained. No third-party raw workbooks are included.

## R09 — held-out follow-up and partial identification
The new [held-out evidence application](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/followup.html) compares capacity-, proximity-, ratio-, BHF- and IHFI-based review priorities at equal K. Historic monthly December 2018–2024 baselines are adjudicated against final annual EIA-860 generator records through 2025. December endpoint monthly reporting supplies a second registry-state check, not independent measurements. Exact bounds retain unresolved identities. The protocol and annual publication-lag guard are frozen; calibration uses only same-horizon mature cohorts. The common plant-shift assumption is audited against observed labels. A failure to outperform a simple baseline or an incompatible model is evidence, not a reason to drop a cohort.

    python download_followup_r09.py --raw /path/to/eia
    python build_followup_r09.py --raw /path/to/eia --out private_followup
    python experiment_r09.py --data private_followup --out results
    python make_app_r09.py
    node docs/test-followup.js

The source manifest pins the original EIA downloads. When an agency revision changes a hash, do not silently substitute; recover the archived version or make a separately identified replication. Full per-unit linkage and ranking audits are retained in the private research package; only aggregates and original code are published. No physical-delay, causal, reliability, emissions or policy-superiority inference is made from registry labels alone.

R09 independent audit (optional second parser):

    python build_followup_regex_r09.py --raw /path/to/eia --out private_followup_regex
    python verify_r09_independent.py --data private_followup --other-parser private_followup_regex
    python status_comparator_r09.py --data private_followup --out results

The two extraction methods independently parse the source spreadsheet cells; they share the same declared linkage rules. The second audit independently re-sums Decimal capacity and set differences for all 91 primary policy rows, checks group conflicts, rank permutations and the annual publication guard. The complete aggregate policy metrics are also supplied in a compressed CSV (gunzip -c results/R09_policy_metrics.csv.gz). The construction-status comparator is explicitly exploratory and not tuned or part of the frozen primary protocol. See R09_verification.json and R09_independent_verification.json.

## R10 — evidence-gated capacity review
[New R10 interactive evidence review](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/evidence.html) and [research code, aggregate outcomes and protocol](r10/release/README.md). R09 is preserved. The extension measures ideal conditional evidence value separately from ex ante review; no claim of commercial-operation verification or universally superior performance. The private source archive is required to replay the new empirical analysis.

    node docs/test-evidence.js


## Cost-to-Certainty v0.13.0 — independent public replay and cross-domain toolkit
[**Live decision-certification calculator**](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/certification.html) · [Code, citation, examples and reproduction](ctc-v0.13.0/README.md) · [Public replay fixture](ctc-v0.13.0/data/eia_r12/README.md).

The complete R12 decision-certification replay now runs from a public, de-keyed EIA-derived numerical fixture; all 10 outputs were reproduced byte-for-byte, including 560,142 prefix and batch rows. No raw linked identities or restricted source data are released. Six synthetic domain examples and a failure-robust batch planner extend usability; no new manuscript experiment or claim. The archived R12 calculator is [here](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/certification-r12.html). Cite the versioned software via [CITATION.cff](ctc-v0.13.0/CITATION.cff); archive metadata and checksums are included. A DOI is not claimed until an actual archive registers it.

### Three real-data walkthroughs and engineer mode
[Three real-data walkthroughs and beginner guide](docs/R12_REAL_EXAMPLES.md) · [Open the historical examples](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/certification.html#real-examples). The live app now displays two frozen 2023/24 EIA contrasts, all 12 existing budget/failure scenario rows, interactive explanations and a clearly marked practice mode. Original R12 results and the pinned v0.13.0 software archive are unchanged. Zenodo/DOI deposit is deferred until paper acceptance.

The R13 usability/documentation update adds a third worked replay (2023/24 EIA, uniform 10% mask, ratio vs size), an editable record table, local value-only CSV and .xlsx import, report TXT export and print/save as PDF. Existing R12 studies, public data and pinned v0.13.0 archive are unchanged. [Third replay](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/certification.html#certifying-example) · [single-case numeric reproduction](docs/extract_certification_example.py) · [engineer-mode QA](docs/test-certification-engineer.js). No Zenodo before acceptance.
