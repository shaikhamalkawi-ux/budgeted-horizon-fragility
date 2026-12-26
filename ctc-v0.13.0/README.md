# Cost-to-Certainty — Failure-Robust Decision Certification
**Software release 0.13.0 (R12 public reproducibility extension), 27 December 2026.** Original R12 conference results are unchanged. This directory is a standalone, domain-neutral benchmark and calculator: compare any fixed additive contrast with binary labels, incomplete evidence, nonuniform audit costs and capped inconclusive attempts.

- [Live decision-certification calculator](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/certification.html)
- Six synthetic use cases: energy, manufacturing quality, machine-learning evaluation, service delivery, environmental inspection, procurement compliance. These are illustrative, not empirical validation in those domains.
- Public numerical EIA-derived replay inputs reconstruct the complete **R12 decision-certification benchmark** (8 mature cohorts, 440 policy pairs, 17,600 mask scenarios, 10,373 initially uncertified positive-width cases).
- Exact independent enumeration tests; public historical output hashes; CC0 original software/derivatives; EIA attribution retained. No primary manuscript, plant/generator identifiers, linked activity records or third-party raw workbooks are included.

## The mathematical contract
For known signed contribution d and unresolved binary labels z_i, the contrast is d + sum(a_i z_i). Its sharp lower and upper bounds are d + sum(min(0,a_i)) and d + sum(max(0,a_i)). A strict certificate requires L>0 or U<0; zero-width [0,0] is a tie. A successful audit reveals the correct label; an inconclusive attempt leaves it unresolved. Unavailable records remain unknown. The width decrease from a successful audit is |a_i|. For a fixed attempted set, the worst-case reduction under at most f inconclusive attempts is the total selected gain minus the f largest selected gains. Exact robust-width allocation uses the finite-threshold knapsack reduction of Bertsimas and Sim (2003, DOI 10.1007/s10107-003-0396-4). Width reduction and strict sign certification are different. The latter's hindsight oracle uses realized binary outcomes for evaluation only; it is not an executable prospective policy or an optimal adaptive query strategy. Probabilities affect only audit ranking.

## Use on your own data
Python 3.12, pinned NumPy/Pandas versions for historical byte reproducibility:
```sh
python -m pip install -r requirements.txt
python code/cost_to_certainty.py examples/quality_control.json --budget 8 --failures 1
python code/cost_to_certainty.py examples/ml_evaluation.json --budget 8 --failures 1 --method directional
python code/test_public_examples.py
python code/test_decision_certification.py
node code/test_app_node.js
```
Copy an example JSON and replace its records with your own. Each coefficient and known contribution must be in consistent integer units (multiply decimals by an exact scale before passing to the CLI). Audit cost is a positive integer; optional probability lies in [0,1]. Labels: 0, 1, "?" auditable unknown, "U" unavailable, "X" inconclusive. The optional `truth` field is for retrospective evaluation, never needed for operations. The CLI returns actual initial bounds, operational order, exact width batch with worst-case gain, and a hindsight reference only if all auditable truths are supplied. A null minimum means infeasible, not zero cost. The standalone browser app accepts up to three decimal places, local CSV and exports a JSON certificate, with no server-side transmission. The browser restricts exact batch size/budget; larger cases use Python subject to explicit resource limits. A fixed subset's width guarantee cannot promise a particular strict winner without actual labels.

## Fully public reproduction of R12's new historical benchmark
The historical R12 replay used EIA registry outcomes, not operator-certified commissioning, EPA or EIA-923 activity data. The provided 5,694 de-keyed numerical rows contain only an ordinal (for deterministic original tie-breaking), tenths of MW, the registry outcome, frozen plant-disjoint logistic probability, and 11 fixed policy membership flags. EIA government-source fields are public-domain reusable with acknowledgment; original policy memberships and computed model probabilities are our numerical derivatives. This release does **not** reproduce source-record linkage or re-fit the historical models from raw annual files; it reproduces the entire downstream R12 decision-certification experiment from frozen inputs. No identifier, geography, plant attributes, technology, precise date, activity linkage or license-restricted source records are included. The transformation removes keys; it is not a claim of irreversible anonymity of public records. See [data provenance and scope](data/eia_r12/README.md).

```sh
python code/prepare_public_replay.py --out replay_inputs
python code/run_r12.py --r11 replay_inputs --out replay
python code/summarize_r12.py --results replay --aggregate-private
python code/verify_replay.py --replay replay
```
The adapter reconstructs only the minimal legacy input format with synthetic anonymous identifiers; its directory and the three output filename suffixes `_PRIVATE` are inherited implementation names, not identifiers or raw private source records. The adapter verifies the included input SHA-256 manifest. The full replay was actually rerun from these public inputs and **all 10 output files were byte-identical to R12**, including 186,714 prefix and 373,428 batch rows, 17,600 initial rows and all aggregate tables. See `qa/public_historical_replay_QA.json` and `results/`. Outputs are generated locally as needed; no need to download large detailed ledgers. The frozen mask seed is 13112. The original missing labels are retained. Scenario costs and failures are hypothetical; cases overlap. This benchmark is not a field verification experiment. Use the original archive for upstream raw EIA ingestion or all earlier R09–R11 evidence and transfer analyses; those analyses are not part of the public numerical replay.

## Citation and versioning
Please cite the versioned software via [CITATION.cff](CITATION.cff), and cite the companion paper when it is published. No paper publication or DOI is implied. The software release is intended for archival deposit with genuine DOI registration; see `.zenodo.json` and `ARCHIVE.md`. Never cite a hypothetical DOI. The original R12 manuscript and baseline files remain in their previous project release. The six non-energy/energy examples and tests extend software usability only; no new conference science claims or results are asserted.

## References
- Bertsimas & Sim, Robust discrete optimization and network flows (2003), DOI: 10.1007/s10107-003-0396-4.
- Deshpande, Hellerstein & Kletenik, Approximation algorithms for stochastic Boolean function evaluation and stochastic submodular set cover (SODA 2014), DOI: 10.1137/1.9781611973402.107. Related adaptive expected-cost threshold evaluation, different from the fixed-subset hindsight failure guarantee here.
- Kossen et al., Active testing (ICML 2021), https://proceedings.mlr.press/v139/kossen21a.html.
- Hara et al., Active model selection (2024), DOI: 10.1007/s10994-024-06603-1.
- Polo et al., Weak supervision performance evaluation via partial identification (NeurIPS 2024), DOI: 10.52202/079017-4309.
