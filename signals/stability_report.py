"""Build the Markdown audit directly from the order replay."""

from statistics import mean

from .replay import table

LABELS = {
    "adaptive": "Adaptive with forecast",
    "adaptive_base": "Adaptive without forecast",
    "equal": "All eligible",
    "two": "Top two",
    "three": "Top three",
    "close_call": "Split close calls",
    "regime": "Market switch",
    "tilted": "50/25/25",
    "swot": "Expense efficiency",
}


def report(out):
    active = [r for r in out["summary"] if r["period"] == "active"]
    main = [r for r in active if r["bps"] == 5]
    groups = [r for r in out["groups"] if r["bps"] == 5]
    pair = ("adaptive", "tilted")
    variants = ("adaptive_base", "adaptive", "close_call", "two", "three", "regime", "tilted")
    recent = [r for r in out["audit"] if r["cutoff"] >= "2025"]
    base = [r for r in out["windows"] if r["active"] and r["bps"] == 5]
    metrics = {
        "signal": "Rule",
        "windows": "N",
        "wins": "Wins",
        "net_pct": "Net %",
        "net_pp": "Excess pp",
        "worst_pp": "Worst pp",
        "dispersion_pp": "SD pp",
        "drag_pp": "Cost pp",
    }

    def tab(rows, fields):
        rows = [dict(r, signal=LABELS.get(r["signal"], r["signal"])) for r in rows]
        return table(rows, fields)

    def window(day, s):
        return next(r for r in base if r["cutoff"] == day and r["signal"] == s)

    def comparison(group, rows):
        return {s: mean(r["net_pp"] for r in rows if r["signal"] == s) for s in variants} | {
            "group": group,
            "n": sum(r["signal"] == "adaptive" for r in rows),
        }

    cross = [
        comparison(g, [r for r in base if r[k] == g])
        for k, pair_names in (
            ("direction", ("rising", "falling")),
            ("volatility", ("calmer", "higher")),
            ("regime", ("normal", "stress")),
        )
        for g in pair_names
    ]
    years = [
        comparison(y, [r for r in base if r["cutoff"].startswith(y)])
        for y in ("2023", "2024", "2025", "2026")
    ]
    years.append(comparison("2026 excluding January", [r for r in base if r["cutoff"] > "2026-02"]))
    matrix = {"group": "Slice", "n": "N", **{s: LABELS[s] for s in variants}}
    dates = [
        dict(
            r,
            original=window(r["cutoff"], "adaptive")["net_pp"],
            spread=window(r["cutoff"], "tilted")["net_pp"],
            stocks=window(r["cutoff"], "tilted")["stocks"],
        )
        for r in recent
    ]
    reconciliation = []
    for year in ("2025", "2026"):
        records = [r for r in dates if r["cutoff"].startswith(year)]
        reconciliation.append(
            dict(
                year=year,
                **{
                    k: mean(r[k] for r in records)
                    for k in (
                        "old_pp",
                        "corrected_pp",
                        "old_adaptive_net_pp",
                        "original",
                        "old_tilted_net_pp",
                        "spread",
                    )
                },
            )
        )
    return f"""# CMIS | Stability of the adaptive Indian auto shortlist

The corrected one-stock strategy earned more on average. Splitting capital across the three leaders reduced the worst shortfall and the variation between windows. **50/25/25 is a research candidate for the next prospective test.** The historical sample is too small to establish consistent performance.

Each result is an arithmetic mean per 20-session decision, with 15 decisions from April 2023 through October 2026 after eight initial training windows. Net excess equals the portfolio price return after simulated costs minus the simultaneous gross Nifty Auto price return. A win means positive excess. SD measures sample standard deviation of excess across windows. Worst means the single lowest excess, not a peak-to-trough drawdown. No annualisation or reinvestment.

## Why the apparent reversal changed

{table(reconciliation, {"year": "Year", "old_pp": "Old gross pp", "corrected_pp": "Correct gross pp", "old_adaptive_net_pp": "Old net pp", "original": "Correct net pp", "old_tilted_net_pp": "Old 50/25/25 net pp", "spread": "Correct 50/25/25 net pp"})}

I found a calendar error in the earlier replay. The prior session list omitted six special trading sessions and included the [15 January 2026 holiday](https://nsearchives.nseindia.com/content/circulars/CMTR72260.pdf). The corrected list adds 12 November 2023, [20 January 2024](https://nsearchives.nseindia.com/content/indices/ind_close_all_20012024.csv), 2 March and 18 May 2024, [1 February 2026](https://nsearchives.nseindia.com/content/indices/ind_close_all_01022026.csv) and [8 November 2026](https://archives.nseindia.com/content/circulars/CMTR76941.pdf). The [sector history](../../signals/data/auto/sector.csv) uses Yahoo Finance Nifty Auto closes supplemented with NSE index reports for missing and special dates. The [manifest](../../signals/data/auto/sources.json) links each source.

* January 2024's 20th session was 9 February instead of 12 February. That changed the subsequent learned factor weights. In January 2026 Eicher had led Force by 0.85 score points. On the corrected history Force led by 1.13. Their gross excess returns differed by 20.71 points. The corrected forecast and no-forecast rules differ in this one selection. No 2026 outcomes were used to fit the January ranking.
* October 2026's exit moved from 11 to 9 November. M&M's gross excess fell from 9.57 to 5.74 points. These two effects explain the change in the one-stock annual mean. The old dates are retained only for the [audit](audit.csv). Gross uses fractional shares. Net includes whole-share sizing and cash. For example, the January 2026 leader left {window("2026-01-12", "adaptive")["cash_pct"]:.2f}% idle at ₹1 lakh.
* All four 2025 selections won. The mean weight on expense-efficiency improvement rose from 56.3% in 2025 to 66.5% in 2026 as its mean rank correlation with forward returns fell from 0.277 to 0.104. See [weights](../auto/weights.csv) and [ranking statistics](../auto/yearly.csv). April 2026's Ashok Leyland ranked first for that factor, last on relative margin and in the 17th percentile for momentum. Efficiency carried 69% of the score. Its May 28 results came after the May 13 exit. The data identify concentration and ranking errors, without establishing what caused the stock price move.
* Both years contained two stress and two normal windows. A simple change in their frequency cannot explain the reversal. July 2026 barely beat a strongly rising benchmark. The January gain dominates the corrected 2026 result.

{table(dates, {"cutoff": "Decision", "regime": "Market", "old_pick": "Old leader", "stocks": "Corrected ranking, top three", "original": "Leader net pp", "spread": "50/25/25 net pp"})}

## All rules after costs

{tab(main, metrics)}

The original adaptive score still updates from prior completed outcomes, including the growth forecast revision. The new rules change position sizing only. Split close calls buys two when the gap is at most five score points. Top two and top three use equal budgets. Market switch buys three in stress and two otherwise. **50/25/25** puts 75% equally in the top three and adds 25% to the leader. Ties share each component including any boundary ties. This last rule was added after inspecting equal-weight results. Its positive average in each slice comes with smaller gains in strong windows. The market switch underperformed the fixed three-stock basket.

## Net excess by year and market condition, pp

{table(years, matrix)}

{table(cross, matrix)}

At the decision close, a negative 60-session Nifty Auto return defines falling. Higher volatility means the standard deviation of the most recent 20 daily percentage changes exceeds that of the trailing 252. Either flag defines stress. Each pair partitions the same observations. These are descriptive slices with overlapping membership across pairs.

## Sensitivity

{tab([r for r in active if r["signal"] in (*pair, "three")], dict(bps="Slippage bp per side", **metrics))}

{tab([r for r in groups if r["signal"] in (*pair, "three") and r["field"] == "exclusion"], dict(group="Exclude from evaluation", **metrics))}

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
"""
