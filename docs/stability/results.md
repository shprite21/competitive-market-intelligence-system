# CMIS | Stability of the adaptive Indian auto shortlist

The corrected one-stock strategy earned more on average. Splitting capital across the three leaders reduced the worst shortfall and the variation between windows. **50/25/25 is a research candidate for the next prospective test.** The historical sample is too small to establish consistent performance.

Each result is an arithmetic mean per 20-session decision, with 15 decisions from April 2023 through October 2026 after eight initial training windows. Net excess equals the portfolio price return after simulated costs minus the simultaneous gross Nifty Auto price return. A win means positive excess. SD measures sample standard deviation of excess across windows. Worst means the single lowest excess, not a peak-to-trough drawdown. No annualisation or reinvestment.

## Why the apparent reversal changed

| Year | Old gross pp | Correct gross pp | Old net pp | Correct net pp | Old 50/25/25 net pp | Correct 50/25/25 net pp |
|---|---|---|---|---|---|---|
| 2025 | 9.235 | 9.235 | 8.650 | 8.650 | 2.883 | 2.883 |
| 2026 | -0.962 | 3.257 | -1.402 | 1.931 | 0.401 | 1.256 |

I found a calendar error in the earlier replay. The prior session list omitted six special trading sessions and included the [15 January 2026 holiday](https://nsearchives.nseindia.com/content/circulars/CMTR72260.pdf). The corrected list adds 12 November 2023, [20 January 2024](https://nsearchives.nseindia.com/content/indices/ind_close_all_20012024.csv), 2 March and 18 May 2024, [1 February 2026](https://nsearchives.nseindia.com/content/indices/ind_close_all_01022026.csv) and [8 November 2026](https://archives.nseindia.com/content/circulars/CMTR76941.pdf). The [sector history](../../signals/data/auto/sector.csv) uses Yahoo Finance Nifty Auto closes supplemented with NSE index reports for missing and special dates. The [manifest](../../signals/data/auto/sources.json) links each source.

* January 2024's 20th session was 9 February instead of 12 February. That changed the subsequent learned factor weights. In January 2026 Eicher had led Force by 0.85 score points. On the corrected history Force led by 1.13. Their gross excess returns differed by 20.71 points. The corrected forecast and no-forecast rules differ in this one selection. No 2026 outcomes were used to fit the January ranking.
* October 2026's exit moved from 11 to 9 November. M&M's gross excess fell from 9.57 to 5.74 points. These two effects explain the change in the one-stock annual mean. The old dates are retained only for the [audit](audit.csv). Gross uses fractional shares. Net includes whole-share sizing and cash. For example, the January 2026 leader left 19.88% idle at ₹1 lakh.
* All four 2025 selections won. The mean weight on expense-efficiency improvement rose from 56.3% in 2025 to 66.5% in 2026 as its mean rank correlation with forward returns fell from 0.277 to 0.104. See [weights](../auto/weights.csv) and [ranking statistics](../auto/yearly.csv). April 2026's Ashok Leyland ranked first for that factor, last on relative margin and in the 17th percentile for momentum. Efficiency carried 69% of the score. Its May 28 results came after the May 13 exit. The data identify concentration and ranking errors, without establishing what caused the stock price move.
* Both years contained two stress and two normal windows. A simple change in their frequency cannot explain the reversal. July 2026 barely beat a strongly rising benchmark. The January gain dominates the corrected 2026 result.

| Decision | Market | Old leader | Corrected ranking, top three | Leader net pp | 50/25/25 net pp |
|---|---|---|---|---|---|
| 2025-01-13 | stress | TVSMOTOR | TVSMOTOR+BAJAJ-AUTO+HEROMOTOCO | 14.208 | 6.376 |
| 2025-04-11 | stress | M&M | M&M+ASHOKLEY+BAJAJ-AUTO | 7.380 | 1.025 |
| 2025-07-11 | normal | FORCEMOT | FORCEMOT+HYUNDAI+ASHOKLEY | 8.139 | 2.090 |
| 2025-10-13 | normal | M&M | M&M+FORCEMOT+HEROMOTOCO | 4.874 | 2.041 |
| 2026-01-12 | normal | EICHERMOT | FORCEMOT+EICHERMOT+ASHOKLEY | 14.149 | 9.287 |
| 2026-04-13 | stress | ASHOKLEY | ASHOKLEY+EICHERMOT+MARUTI | -11.546 | -5.551 |
| 2026-07-13 | normal | ASHOKLEY | ASHOKLEY+MARUTI+HEROMOTOCO | 0.080 | -0.327 |
| 2026-10-12 | stress | M&M | M&M+TVSMOTOR+EICHERMOT | 5.040 | 1.615 |

## All rules after costs

| Rule | N | Wins | Net % | Excess pp | Worst pp | SD pp | Cost pp |
|---|---|---|---|---|---|---|---|
| issuer_score | 15 | 8 | 2.704 | -0.364 | -11.743 | 5.116 | 0.333 |
| peer | 15 | 7 | 2.799 | -0.269 | -11.743 | 5.348 | 0.334 |
| Expense efficiency | 15 | 11 | 6.095 | 3.027 | -11.546 | 8.495 | 0.339 |
| momentum | 15 | 9 | 3.244 | 0.175 | -11.743 | 7.201 | 0.332 |
| retail_growth | 15 | 11 | 4.941 | 1.872 | -7.696 | 5.295 | 0.339 |
| share_change | 15 | 9 | 4.411 | 1.343 | -7.784 | 6.271 | 0.337 |
| financials | 15 | 6 | 1.259 | -1.809 | -11.743 | 4.719 | 0.331 |
| base | 15 | 7 | 2.715 | -0.354 | -11.743 | 5.352 | 0.332 |
| legacy | 15 | 6 | 2.084 | -0.985 | -11.743 | 5.017 | 0.333 |
| bounded | 15 | 7 | 2.715 | -0.354 | -11.743 | 5.352 | 0.332 |
| revision | 15 | 9 | 5.036 | 1.968 | -5.304 | 5.693 | 0.339 |
| revised | 15 | 6 | 2.128 | -0.940 | -11.743 | 5.218 | 0.331 |
| Adaptive without forecast | 15 | 10 | 4.864 | 1.796 | -11.546 | 6.602 | 0.340 |
| Adaptive with forecast | 15 | 11 | 6.000 | 2.932 | -11.546 | 7.179 | 0.338 |
| All eligible | 15 | 7 | 2.694 | -0.374 | -4.254 | 2.166 | 0.361 |
| Split close calls | 15 | 11 | 4.989 | 1.920 | -11.546 | 6.348 | 0.341 |
| Top two | 15 | 10 | 4.083 | 1.015 | -5.981 | 4.056 | 0.342 |
| Top three | 15 | 9 | 3.955 | 0.887 | -3.670 | 2.700 | 0.352 |
| Market switch | 15 | 8 | 3.568 | 0.500 | -4.048 | 3.135 | 0.346 |
| 50/25/25 | 15 | 10 | 4.519 | 1.451 | -5.551 | 3.632 | 0.348 |

The original adaptive score still updates from prior completed outcomes, including the growth forecast revision. The new rules change position sizing only. Split close calls buys two when the gap is at most five score points. Top two and top three use equal budgets. Market switch buys three in stress and two otherwise. **50/25/25** puts 75% equally in the top three and adds 25% to the leader. Ties share each component including any boundary ties. This last rule was added after inspecting equal-weight results. Its positive average in each slice comes with smaller gains in strong windows. The market switch underperformed the fixed three-stock basket.

## Net excess by year and market condition, pp

| Slice | N | Adaptive without forecast | Adaptive with forecast | Split close calls | Top two | Top three | Market switch | 50/25/25 |
|---|---|---|---|---|---|---|---|---|
| 2023 | 3 | 0.468 | 0.468 | -0.078 | 0.341 | 0.349 | -1.445 | 0.253 |
| 2024 | 4 | 0.061 | 0.061 | 0.061 | -0.991 | 1.256 | 0.422 | 1.112 |
| 2025 | 4 | 8.650 | 8.650 | 7.681 | 4.663 | 1.177 | 2.914 | 2.883 |
| 2026 | 4 | -2.329 | 1.931 | -0.482 | -0.123 | 0.631 | -0.378 | 1.256 |
| 2026 excluding January | 3 | -2.142 | -2.142 | -2.551 | -2.072 | -1.319 | -2.411 | -1.421 |

| Slice | N | Adaptive without forecast | Adaptive with forecast | Split close calls | Top two | Top three | Market switch | 50/25/25 |
|---|---|---|---|---|---|---|---|---|
| rising | 10 | 1.239 | 2.943 | 1.937 | 0.655 | 1.409 | 0.828 | 1.884 |
| falling | 5 | 2.909 | 2.909 | 1.888 | 1.734 | -0.157 | -0.157 | 0.584 |
| calmer | 7 | 1.594 | 4.028 | 2.824 | 1.351 | 1.975 | 1.146 | 2.555 |
| higher | 8 | 1.972 | 1.972 | 1.129 | 0.720 | -0.065 | -0.065 | 0.485 |
| normal | 6 | 1.949 | 4.789 | 3.385 | 1.395 | 2.363 | 1.395 | 3.071 |
| stress | 9 | 1.693 | 1.693 | 0.944 | 0.761 | -0.097 | -0.097 | 0.371 |

At the decision close, a negative 60-session Nifty Auto return defines falling. Higher volatility means the standard deviation of the most recent 20 daily percentage changes exceeds that of the trailing 252. Either flag defines stress. Each pair partitions the same observations. These are descriptive slices with overlapping membership across pairs.

## Sensitivity

| Slippage bp per side | Rule | N | Wins | Net % | Excess pp | Worst pp | SD pp | Cost pp |
|---|---|---|---|---|---|---|---|---|
| 0 | Adaptive with forecast | 15 | 11 | 6.101 | 3.033 | -11.452 | 7.179 | 0.238 |
| 0 | Top three | 15 | 9 | 4.050 | 0.982 | -3.584 | 2.698 | 0.257 |
| 0 | 50/25/25 | 15 | 10 | 4.614 | 1.546 | -5.471 | 3.632 | 0.254 |
| 5 | Adaptive with forecast | 15 | 11 | 6.000 | 2.932 | -11.546 | 7.179 | 0.338 |
| 5 | Top three | 15 | 9 | 3.955 | 0.887 | -3.670 | 2.700 | 0.352 |
| 5 | 50/25/25 | 15 | 10 | 4.519 | 1.451 | -5.551 | 3.632 | 0.348 |
| 10 | Adaptive with forecast | 15 | 10 | 5.903 | 2.835 | -11.614 | 7.170 | 0.438 |
| 10 | Top three | 15 | 8 | 3.861 | 0.792 | -3.731 | 2.697 | 0.446 |
| 10 | 50/25/25 | 15 | 10 | 4.429 | 1.361 | -5.608 | 3.626 | 0.441 |
| 25 | Adaptive with forecast | 15 | 10 | 5.601 | 2.533 | -11.893 | 7.167 | 0.738 |
| 25 | Top three | 15 | 8 | 3.577 | 0.509 | -3.987 | 2.701 | 0.730 |
| 25 | 50/25/25 | 15 | 10 | 4.148 | 1.080 | -5.850 | 3.625 | 0.722 |
| 50 | Adaptive with forecast | 15 | 10 | 5.104 | 2.035 | -12.306 | 7.152 | 1.238 |
| 50 | Top three | 15 | 6 | 3.103 | 0.034 | -4.415 | 2.709 | 1.204 |
| 50 | 50/25/25 | 15 | 9 | 3.680 | 0.612 | -6.228 | 3.620 | 1.189 |

| Exclude from evaluation | Rule | N | Wins | Net % | Excess pp | Worst pp | SD pp | Cost pp |
|---|---|---|---|---|---|---|---|---|
| omit 2025 | Adaptive with forecast | 11 | 7 | 3.371 | 0.852 | -11.546 | 7.043 | 0.333 |
| omit 2026-01 | Adaptive with forecast | 14 | 10 | 5.413 | 2.130 | -11.546 | 6.718 | 0.341 |
| omit 2025 and Jan 2026 | Adaptive with forecast | 10 | 6 | 2.287 | -0.478 | -11.546 | 5.788 | 0.337 |
| omit 2025 | Top three | 11 | 6 | 3.301 | 0.781 | -3.670 | 2.901 | 0.349 |
| omit 2026-01 | Top three | 14 | 8 | 3.770 | 0.487 | -3.670 | 2.295 | 0.354 |
| omit 2025 and Jan 2026 | Top three | 10 | 5 | 2.976 | 0.211 | -3.670 | 2.319 | 0.351 |
| omit 2025 | 50/25/25 | 11 | 6 | 3.449 | 0.930 | -5.551 | 3.956 | 0.344 |
| omit 2026-01 | 50/25/25 | 14 | 9 | 4.174 | 0.891 | -5.551 | 3.024 | 0.348 |
| omit 2025 and Jan 2026 | 50/25/25 | 10 | 5 | 2.859 | 0.094 | -5.551 | 2.976 | 0.344 |

Exclusions change only the evaluation sample. The models retain all earlier training windows. No unobserved test year remains. The universe was selected retrospectively, the rules were compared after seeing outcomes, and four decisions per full year give little precision. Freeze the ranking and allocations before future windows and keep every loss.

## Execution and reproducibility

Each window resets to ₹100,000. Buy at the next open plus 5 bp, sell at the twentieth close less 5 bp in the main run. Whole shares must fit the per-name budget including buy charges. Idle cash earns zero. An unaffordable allocation stays in cash, including some all-issuer slices. Multiply Ashok Leyland shares by two across the July 2025 bonus. Exclude dividends, income tax, financing, additional market impact and unmodelled execution constraints. The price index has no transaction costs. The secondary basket comparison charges the same costs to both sides. Costs in the table are fees plus slippage on the same share quantities. They exclude the effect of rounding the position down.

This is a delivery-cost scenario with zero brokerage, 0.1% STT each side, 0.015% buy stamp duty, ₹10 per crore SEBI fee, 18% GST on exchange, SEBI and IPFT fees, and a uniform ₹15.34 all-in DP charge per stock sold. Charges use continuous amounts without contract-note rounding. DP is a standardised assumption across dates. See [delivery charges](https://zerodha.com/charges) and [IPFT](https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/ipft-charges).

| Effective period | NSE ₹ per crore | IPFT ₹ per crore |
|---|---|---|
| Through March 2023 | 345 | 0.01 |
| [April 2023](https://zerodha.com/marketintel/bulletin/347967/revision-in-transaction-charges-and-stt-from-1st-april-2023) | 325 | 10 |
| [April 2024](https://zerodha.com/marketintel/bulletin/373933/revision-in-nse-transaction-charges-from-april-1-2024) | 322 | 10 |
| [October 2024](https://zerodha.com/marketintel/bulletin/391488/revision-in-transactions-charges-from-1st-october-2024) | 297 | 10 |
| [March 2026](https://noticeblue.com/circulars/da38b2d3-25f8-407e-97c2-164431755f22) | 307 | 0.01 |

Run `python -m signals.study --out docs/auto` followed by `python -m signals.stability --out docs/stability`. Check the [study design](../auto/methodology.md), [summary including warm-up](summary.csv), [all groups](groups.csv), [window returns and decision hashes](windows.csv), [trade accounting in rupees](orders.csv) and [calendar reconciliation](audit.csv). The first eight decisions use the fixed base ranking.
