# Reconstructing the £21,123.91 difference

## 1. Match the starting exposures

The [intermediate holding](../data/intermediate.csv) has £1 million face value. The [barbell](../data/barbell.csv) combines a shorter and a longer gilt. Its two nominal amounts solve two conditions, matching the first portfolio’s dirty value and parallel DV01. Dirty value includes accrued interest. DV01 measures the estimated loss for a one basis point parallel rise in yields.

## 2. Change the slope

Use the [steepener](../reports/scenario-definitions.csv) on 22 September 2022. Lower rates by 50 basis points through year two, leave year ten unchanged and raise rates by 50 basis points from year twenty. Interpolate linearly between those points. Settlement and cash entitlement stay fixed.

## 3. Trace the result to individual holdings

| Holding | Change in model value |
|---|---:|
| Intermediate · GB00BM8Z2T38 | +£3,550.47 |
| Short · GB00BK5CVX03 | +£5,336.12 |
| Long · GB00BJQWYH73 | −£22,909.57 |

The barbell loses £17,573.45. The difference between portfolios uses full precision, so subtracting the rounded table values can vary by a penny.

Run this from the repository root with Python 3 to check the saved results offline.

```python
import csv
from math import isclose

with open("reports/risk-attribution.csv", newline="") as source:
    rows = [r for r in csv.DictReader(source) if r["scenario"] == "steepener"]

def change(name):
    portfolio = [r for r in rows if r["portfolio"] == name]
    total, = [r for r in portfolio if r["isin"] == "PORTFOLIO"]
    pnl = sum(float(r["pnl_gbp"]) for r in portfolio if r["isin"] != "PORTFOLIO")
    assert isclose(pnl, float(total["pnl_gbp"]), rel_tol=0, abs_tol=1e-7)
    return pnl

print(f'£{change("Intermediate") - change("Barbell"):,.2f}')
```

## 4. Interpret the difference

A parallel shock assigns the same rate move to every maturity. The steepener moves opposite ends of the curve in different directions, exposing how much of the barbell’s risk sits in the long gilt. The result is a hypothetical valuation change. A realised return would also depend on elapsed time, coupon receipts, funding and trading prices.

See the [pricing conventions](METHODOLOGY.md) and [replay instructions](../README.md#offline-verification) to rebuild the underlying valuations.
