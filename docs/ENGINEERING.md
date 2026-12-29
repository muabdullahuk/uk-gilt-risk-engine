# Developer and validation guide

The application uses local content-addressed files, a small audited security master and standard-library numerical routines. Three securities and a handful of snapshots do not require a database. Local immutable files make byte-for-byte inspection and backup straightforward. Only the Excel ingestion step imports openpyxl. There is no SQL, browser token, outbound analytics, trading client or cloud dependency.

```mermaid
flowchart TD
  A["Official ZIP"] --> B["Validate and normalise"]
  B --> C["Private raw archive and versioned snapshots"]
  D["DMO terms and holiday dates"] --> E["Schedule and entitlement"]
  C --> F["Spot discounting"]
  E --> F
  E --> G["Scalar yield pricing"]
  F --> H["Portfolio and shocks"]
  G --> H
  H --> I["CLI"]
  H --> J["Loopback browser"]
  H --> K["Pinned study"]
```

| Module | Responsibility |
|---|---|
| sources, persistence | Exact sheet parser, time-bounded download, private checksums, versioned files, atomic date index |
| conventions, schedules | Supported identities, holiday lookup, issue schedule, close-of-record entitlement, actual accrual |
| pricing, curves, units | Scalar price/yield inversion, day-to-tenor mapping, interpolation, discount factors, unit annotations |
| risk, study | Validated complete holdings import, exact holding repricing, positive-loss DV01, linear matching and replay |
| cli, ui, web/ | JSON CLI and six local views. Loopback-only Python HTTP server. Uploaded CSV is held in the browser and sent to this process on Apply. |
| audit/, tests/ | QuantLib, benchmark, browser, operational and mathematical checks |
| data/, reports/ | Reviewed public inputs and derived model evidence. Private holdings and raw archive stay outside Git. |

## Extend carefully

Add an original prospectus and first-coupon verification before editing instruments.csv. Compare the new gilt's terms and calendar to official examples. Add maturity, ex-window and any stub regression cases. Long first coupons are not supported. Add/refresh calendar holidays, inspect the dated support matrix and update the source register. Re-run tests, the independent benchmark and the pinned study; revise the version when any financial result changes. The release archive includes conventional UK gilt terms known for the three named securities only. The solution assumes fixed month/day pairs supported by their contracts; end-of-month cycle generation for a new instrument needs review.

## Review independent evidence

- reports/quantlib.csv contains all 57 measurement pairs. QuantLib 1.40 uses UK Settlement calendar, explicit settlement date, zero additional settlement days, backward semiannual generation, unadjusted contractual dates, Actual/Actual ISMA yield day count and semiannual compounding. Coupons and principal are discounted under QuantLib's bond machinery for yield prices. QuantLib treats its ex date as the first excluded date. Six business days before contractual date in the chosen matrix gives that date, while the DMO's seventh day is inclusive. Do not blindly apply that mapping to an untested security or irregular event. All yield cross-checks are after the first coupon. For curve PV, QuantLib independently generates the flows, adjusts actual payments following, uses its own Actual/Actual ISDA, LinearInterpolation and InterestRate discount factor. Shared primary inputs and the stated entitlement policy remain common assumptions.
- Numerical tolerance for independent GBP/100 values is absolute 10⁻⁸ (far smaller than a tradable penny); report signed and absolute differences. DMO comparisons use absolute 0.5×10⁻⁶ for six-decimal prices, 0.5×10⁻⁹ for nine-decimal yields; source rounding dominates a relative epsilon. The reopening comparison is at 12 decimals. Analytical risk tolerances are specified in tests in the relevant units, with separate absolute and relative checks.
- DMO price/yield example pages 1–2 give two conventional gilts, eight settlements, 8% Dec 2015 (y=0.04445; dirty-target 135) and 6.75% Nov 2004 (y=0.04634; dirty-target 108). tests/test_bonds.py preserves all r/s, n, entitlements and published outputs. Settlement dates are 24, 26, 27 May and 7 June 1999; 10, 17, 18 and 26 May 1999. These cases use the post-November-1998 actual/actual cycle and inclusive record boundary, consistent with v4. Index-linked examples are inapplicable. Separately the DMO publishes the exact 2032 coupon boundary, first cash and reopening AI.
- Deterministic CI uses no network. The release's genuine-source integration runs separately via tests/archive_integration.py with the user's raw ZIP. It repeats an import, rejects a missing requested date atomically, simulates an upstream revision inside the test, and recovers the original pinned row. reports/refresh.json records successful HTTPS retrieval. Staleness is a displayed calendar age and fixed observation date, with no fresh/latest substitution.
- Signing a model off requires passing the numerical checks, not just opening the interface. Pinned reproduction also hashes the model output. reports/performance.json measures one warm single-process full-portfolio workload, excluding startup, parsing and network I/O. A Chromebook's runtime will differ.
- CI configuration is supplied. Execution on a hosted CI runner is untested. No external service was created.

## Discrepancy log and operating limits

| Item | Expected | Measured | Cause and disposition |
|---|---|---|---|
| Master schema first run | Read annual percentage | KeyError before valuation | Used field coupon instead of coupon_pct. Corrected lookup and verified all three published first coupons. |
| Per-£100 independent comparisons | Difference within 10⁻⁸ | Max 4.2633×10⁻¹³ | Floating-point rounding; pass. Per-case residuals retained in CSV. |
| 2032 auction accrued | 0.220108695652 | 0.22010869565217392 | Published rounding, pass. |
| Key-rate sum vs parallel | Within 2 ppm or £10⁻⁷/bp | Intermediate −£0.00003422/bp; barbell −£0.00009067/bp | Separate central bumps have different cubic terms, pass. |
| 100 bp slope-free scalar approximation | Compare with same-yield repricing | See research report | Curvature and higher derivatives, not an implementation failure. |
| Browser runner | Installed Chromium launcher runs | System shim executable missing | Used separate Chromium 138 headless binary. Six views and CSV workflow then passed. |
| Gilt issue directory | Find official XML | Initial guessed endpoint 404 | Followed DMO data catalogue to XmlDataReport?reportCode=D1A; retrieved and cross-checked current records. |
| Observed-price residual | Lawful date-matched source | Unavailable | Tradeweb observations excluded; never fill from a model. |
| Historic realised results | Position ledger, coupons, reinvestment | Outside release | Frozen-date scenarios only. |
| Unannounced holidays | Know future closure dates | Unavailable by definition | Projected calendar, local version pinned. |
| ARM and physical ChromeOS | Run on actual device | Untested | Debian clean installation and Chromium tests completed. Optional QuantLib may need x86-64 validation environment. |

Use a trusted local device. Small input caps, parameter-free file paths for HTTP routes, no persistent upload endpoint and loopback binding limit the personal server's scope. The CLI and browser return explicit errors for missing snapshots or ineligible settlements. Code paths for extraordinary network failures and every possible malformed third-party file are not exhaustively verified.

The calendar audit (reports/calendar-check.txt) compared every one of the 8,401 dates from 2019 through 2041 with QuantLib's UK settlement calendar. The barbell bump sweep in reports/bump-convergence.csv compares the central difference with Σ PV × τ / 10000 at same-day settlement. The 1 bp discrepancy was £0.00033451/bp and the 0.5 bp discrepancy £0.00008363/bp. At 0.00001 and 0.000001 bp the differences changed sign at approximately £10⁻¹³/bp, the numerical noise floor for this workload.

The v1.0.1 audit adds per-date checks and a separate NumPy/QuantLib scenario oracle. Audit dependencies recorded in reports/Gilt-Risk-Quality-Audit.md. For the independent scenario sweep, import the six dates listed in reports/scenario-qa.json before running audit/scenario_oracle.py. The oracle derives coupon dates with QuantLib, discounts the base and shocked flows separately, and compares their difference with the engine's expm1 calculation. First coupons in the scenario oracle use the official prospectus amounts.
