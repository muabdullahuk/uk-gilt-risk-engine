# Data and permissions

The evidence register sources.csv records exact URLs, versions, access dates, checksums, field use, units, frequency, lag and restrictions. Contains public sector information licensed under the Open Government Licence v3.0. UK Debt Management Office, Crown copyright. Source for fitted nominal curves: Bank of England. No publisher endorsement. Data retain their own terms.

The Bank's general resources terms permit personal or internal non-commercial downloads. Its Database has a distinct OGL statement; the separate downloadable spreadsheets have not been assumed to share it. This release includes retrieval software, identifiers and calculated research outputs. Raw Bank ZIPs and spot-node files remain on the user's device. One on-demand archive retrieval serves multiple dates. curl obeys transient-error retry rules and Retry-After with bounded time, size and retries. No polling, live service or authentication. Obtain permission before redistributing raw curve data or deploying a service. Tradeweb end-of-day prices have separate use rights; the DMO archive ending in July 2017 predates all three issues. Observed-price residuals are unavailable.

## Input and output dictionary

| Field | Meaning |
|---|---|
| portfolio_id, isin, nominal_gbp | One named research portfolio per CSV, one positive face amount in GBP per supported ISIN. Short positions excluded. |
| issue, first, first_amount | Original issue date, first contractual coupon date, published cash £/100. No reopen reset. |
| coupon_pct, frequency, redemption | Annual percent of nominal, payments/year, GBP principal per £100. |
| start, quasi_start, contractual, payment | Actual accrual start, preceding regular reference date, unshifted accrual end/coupon due, following business payment day. |
| last_entitled, entitled | Inclusive record date; buyer's rights under stated settlement. Applies to final redemption too. |
| observation, nodes, missing_tenors | Source date, (year, continuous annual percent) pairs, missing published columns. |
| member_sha256, parser, snapshot key | Workbook byte digest, schema revision, SHA-256 of canonical normalized JSON including workbook identity. |
| receipt.utc, archive_sha256 | UTC retrieval/import time, raw ZIP identity. Download time never changes observation. |
| dirty_per100, settlement_df_ratio, pv_per100 | Model price, D(payment)/D(settlement), cash present value on settlement basis. |
| clean_gbp, accrued_gbp, dirty_gbp, valuation_pv_gbp | Settlement clean, AI, dirty and distinct valuation-date PV. |
| curve_dv01_gbp_per_bp, yield_dv01_gbp_per_bp | Positive estimated loss/bp, bumping respectively all spot rates or each redemption yield. |
| key_rate_gbp_per_bp | Keys in years, positive loss contributions in GBP/bp. |
| pnl_gbp, pnl_pct, approx_gbp, residual_gbp | Signed repriced difference, percent of dirty base, linear key-rate estimate and exact minus estimated. |
| observed_price | Null throughout release. A typed clean input to the inspector remains user supplied. |
| status, coverage, errors | Complete or partial result; eligible/total count; per-ISIN errors. Partial totals suppressed. |
| receivables | Outside prospective buyer model. No acquired-lot ownership ledger. |
| trade_date | Optional CLI input; UK regular T+1. If omitted settlement is explicitly assumed. |
| model_yield_decimal, yield_shock_bp | Annual nominal decimal model yield and signed scalar shock in bp. |
| bucket | Remaining maturity ≤5, (5,15], >15 years; separate from key-rate sensitivity. |

Use data/instruments.csv for fully sourced terms and data/support.csv for D1A snapshot coverage. A source release changing a workbook hash creates a new snapshot even if the observed row is unchanged. Receipts preserve this distinction. The atomic index is updated last under an exclusive local write lock; interrupted imports can leave unreferenced immutable files, not partially updated date pointers. Parsing a specified set retains all eligible nodes on the selected sheet/dates, and explicitly scopes out other dates/sheets. Entire raw ZIP preserved privately for inspection. Publication timing and revision vintage are insufficient for an as-known-at-the-time claim.
