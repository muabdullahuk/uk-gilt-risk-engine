# Five-minute graduate interview demonstration

**0:00–0:45 · Ask a question.** Open Portfolio comparison. “Can two government-bond portfolios lose very different amounts when their initial values and parallel DV01 agree?” Point to the two approximately £798,989 portfolio values and £709.78/bp sensitivities. Identify 22 September 2022, the historical model date.

**0:45–1:35 · Show who earns the money.** Open reports/entitlement.csv. Use the £0.50 January 2025 coupon on the 2032 gilt. Explain the inclusive 22 January record date and why the 23 January buyer has negative accrued interest. Open the issuer prospectus in Instrument inspector. Show dates, amounts, D(payment)/D(settlement) and an entitled row.

**1:35–2:20 · Explain the match.** Select Portfolio comparison, then Holdings. The intermediate position is £1m nominal. Solve a two-by-two linear system in short and long nominal to match value and curve DV01. Both results are positive. Publish the penny rounding and predeclared tolerances.

**2:20–3:20 · Apply the same twist.** Open Scenario laboratory using the barbell sample. Show −50 bp through 2y, zero at 10y, +50 bp at 20y and beyond. The short holding gains roughly £5,336 while the long holding loses £22,910. Return to the comparison to show the intermediate portfolio's gain. Discuss the concentration of £490.68/bp at the barbell's 20y node.

**3:20–4:10 · Test approximation.** Open the scalar-yield experiment and compare duration-only and duration-plus-convexity estimates to exact repricing under the same scalar yield shock. Use the historical frozen-date scenario to explain the difference between an observed shock and realised performance.

**4:10–5:00 · Defend the numbers.** Open Validation. Point to the published DMO examples, QuantLib measurement rows, saved manifest and pinned snapshots. State the three-instrument scope, prospective-buyer boundary and absence of executable prices. Show the reproduction command in README.

## Ten technical questions

1. **Why use an ISIN?** A coupon/year nickname may be ambiguous. The engine uses a checksum-validated identifier and a small reviewed master.
2. **Why can AI be negative?** After the inclusive record date a buyer misses the coupon. Rebate interest compensates for the remaining contractual days.
3. **Can a buyer receive principal the day before maturity?** The final record date governs principal too. This release rejects settlement in the final ex window.
4. **Why two payment clocks?** The DMO yield formula follows unadjusted quasi periods; the curve values actual payment dates. An adjusted date does not lengthen the preceding accrual period.
5. **Why divide by D(s)?** Discounted flows are present values on v. Dividing by the same curve's settlement DF expresses the price on s.
6. **Is DV01 a loss or a P&L?** Positive curve DV01 reports approximate sterling loss on a 1 bp rise. Signed P&L is shocked minus initial dirty value.
7. **Why doesn't a matching DV01 match a twist?** Parallel DV01 adds node exposures. Two different maturity profiles can have the same sum while receiving opposite local rate moves.
8. **When does convexity improve approximation?** On a common scalar-yield shock it adds the quadratic Taylor term. For the intermediate portfolio at +100 bp it reduces the absolute error from about £3,209 to £109.
9. **Why is the historical calculation reproducible?** The manifest fingerprints security terms, holiday calendar, code and dated workbook-derived snapshots. A later archive revision generates a different identity.
10. **What would be needed for actual holding-period return?** Acquisitions, dated entitlement ownership, cash received, date ageing, reinvestment/financing and a valuation convention on both dates. The delivered September calculation freezes dates.

## CV project bullets

- UK gilt valuation and risk engine covering three prospectus-verified securities, with an inspectable sterling cash-flow schedule, ex-dividend entitlement and historical spot-curve valuation.
- Validation against 57 QuantLib calculations, eight DMO price examples and eight inverse-yield benchmarks, with versioned inputs and reproducible portfolio results.
- Matched-portfolio study isolating a £21,124 difference in fully repriced P&L under a specified curve steepener despite matching parallel DV01 to within £0.000003/bp.

## LinkedIn project description

What can a single duration number hide? This UK gilt research project compares an intermediate bond portfolio with a short-and-long combination using three actual government securities and historical Bank of England curves. On 22 September 2022 the two hypothetical portfolios had almost identical model values and parallel DV01. A preselected steepener produced a £3,550 gain in one and a £17,573 loss in the other. The local Python workstation lets a reader follow that difference back to named holdings, dated cash flows and individual key-rate exposures. The project includes published DMO examples, independent QuantLib comparisons and a reproducible run manifest. Scope: historical model valuation and scenario analysis.

These descriptions refer to the delivered project. Describe your own implementation, review and AI assistance according to the work you personally perform.
