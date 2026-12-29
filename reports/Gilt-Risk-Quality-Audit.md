# UK Gilt Portfolio Valuation and Risk Engine
## Quality audit · 25 November 2026 · Release v1.0.1

**Verdict.** The published v1.0.0 portfolio results reproduced. The extended audit found no pricing or accrued-interest failures for the three supported gilts at the stated tolerances. It identified genuine defects in reproducibility verification, presentation of missing values and input handling. Use the corrected v1.0.1 archive for new work. The audit applies to the local historical research system.

### What was tested

The starting ZIP was resolved from the previously delivered file. Both copies had SHA-256 5fb4b30bcbca24d30addc0ea212c90e844ed3d367de7af977f095bd7b3675d93. Its ZIP integrity check, Git object check, 15 original deterministic tests, official HTTPS refresh, pinned replay, independent benchmarks, archive integration and Chromium workflow were rerun. A new clone was used for corrections and the expanded tests.

| Check | Actual result | Evidence inside the archive |
|---|---|---|
| Entire eligible settlement range | 9,543 business dates, 38,172 dirty prices at −1%, 0%, 3.25% and 12%, and 9,543 accrued amounts. All passed. | reports/lifetime-qa.json, audit/lifetime_check.py |
| Source conventions | Original DMO example and reopening-accrual tests passed. QuantLib UK Settlement agreed for all 8,401 calendar dates from 2019 through 2041. Future days use projected holidays. | tests/test_bonds.py, reports/calendar-check.txt |
| Published benchmark matrix | All 57 price, accrual and curve-PV comparisons passed. Maximum absolute difference 4.27 × 10⁻¹³ or less per £100. | reports/quantlib.csv |
| Independent scenario calculation | 549 holding/scenario cases using six real observations, three settlement lags and £100,000 nominal per holding. Maximum absolute signed-P&L difference £4.75 × 10⁻¹¹ or less. | reports/scenario-qa.json, audit/scenario_oracle.py |
| Risk aggregation | Clean/dirty reconciliation, nominal scaling, delayed settlement, key-rate reconciliation, zero shock, yield round trips, historical curve rebuild and partial coverage passed. | tests/test_portfolio.py, reports/bump-convergence.csv |
| Source ingestion and recovery | Official file retrieved, two archive workbook generations parsed; repeated imports, missing-date rollback, revision retention, concurrent distinct-date imports and pinned replay passed. | reports/archive-check.txt, reports/concurrent-replay.json |
| CLI and interface | Six views, zero/custom shocks, invalid-input recovery, saved study access after an error, CSV import/export, partial coverage and narrow-viewport layout exercised. Three malformed local HTTP requests returned 400. | audit/cli_smoke.py, audit/browser_smoke.py, reports/browser-check.txt |
| Deterministic tests | 21 passed, including a run in a fresh virtual environment with no optional packages. Python compilation and JavaScript syntax checks passed. | reports/deterministic-tests.txt, tests/test_release_qa.py |
| CPU measurement | 3 positions × 201 scenarios in 0.311 s on a warm single-process Intel Xeon Platinum 8573C x86-64 run. Excludes network and disk. | reports/performance.json |

### How to interpret the numerical checks

The lifetime sweep used QuantLib 1.40's independent bond/yield and accrued-interest machinery. For regular periods the dirty-price tolerance was £10⁻⁸ per £100 and the largest difference was £4.98 × 10⁻¹³ or less. During the first short period the engine uses the prospectus cash rounded to six decimals; QuantLib calculates an unrounded coupon. The stub tolerance was £0.00000051 per £100, allowing for the cash rounding and a small discount effect at negative yield. The largest observed stub difference was £0.0000004791 or less. The accrued-interest tolerance was £10⁻⁸; maximum difference was below £1.12 × 10⁻¹⁴. These comparisons share the issue terms and financial conventions. They exercise distinct implementations.

For the scenario oracle, QuantLib generated the payment schedule and Actual/Actual ISDA clock. NumPy interpolated the rates. Base and shocked cash flows were discounted separately, including both settlement denominators. The comparison used each engine scenario's explicit supplied shock nodes and a £10⁻⁷ absolute tolerance per £100,000 position. It tests the valuation of a specified shock; it does not independently infer the historical shock from a second data vendor. Numerical agreement establishes consistency under the model assumptions. Executable market prices remain unavailable.

### Defects and corrections

| Finding on v1.0.0 | Correction and check in v1.0.1 |
|---|---|
| A manifest with empty file and curve fingerprints and a missing commit could report successful verification. | Require complete engine, input and dependency hashes, both dated curve pins and a valid revision. On a Git clone check the tracked input tree against that revision. For the default study also verify the packaged output. Test incomplete manifests explicitly. |
| The inspector reported a future entitled cash flow's PV as zero without a curve. | Return unavailable for an unvalued entitled flow, and zero for a payment the buyer does not earn. Updated schedule CSV uses blank cells for unavailable values. |
| A subnormal sterling nominal passed validation and crashed valuation. Malformed custom pairs or a corrupt local archive could emit a traceback. | Reject amounts below the reliable per-£100 floating point range, validate pair shapes and return a controlled import error. CSV import also accepts a UTF-8 byte-order mark. |
| A failed calculation disabled navigation to saved comparison and validation views. Partial portfolios could display NaN% weights. | Keep those views accessible, display unavailable weights, and exercise both states in Chromium. |
| The browser read the base snapshot twice during one calculation. A concurrent revision could associate one version's input metadata with another version's value. | Read a single snapshot for pricing and metadata. A regression asserts a single read. CLI stress/value and browser responses identify the actual snapshots; historical scenarios carry both. The browser discards superseded calculation responses. |

The complete two-portfolio numerical output has the same SHA-256 in both releases: af9ae94dc0e72eb31a3a92495da989c74f42ce12b0851d2ba735b7141675aa95. The £21,123.91 difference under the preselected steepener therefore stands.

### Reproduce

Follow the README installation procedure. The core unit suite runs without QuantLib. To run the additional numerical audits, install the optional validation requirements and NumPy 2.3.5 in the audit environment. This run used Python 3.12.14, openpyxl 3.1.5, QuantLib 1.40, NumPy 2.3.5, Playwright 1.62.0 and Chromium 138.0.7204.0. Pinned numerical replay was also checked with Python 3.13.5.

```bash
./gilt-risk verify
./gilt-risk data refresh --dates 2021-12-02 2022-09-22 2022-09-27 2024-02-29 2025-01-22 2025-01-23
./gilt-risk case-study reproduce --manifest reports/run.json
python audit/lifetime_check.py
python audit/scenario_oracle.py
```

**Remaining limits.** Physical Chromebooks, ARM installations and a hosted CI runner were not exercised. Rights-cleared observed-price comparisons remain blocked. Realised holding-period performance, existing-holder receivables and instruments outside the three-gilt master remain outside the release. This audit covers local read-only workflows; it is not a production security certification or a validation of the Bank's underlying curve-fitting model.
