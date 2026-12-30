"""Export the full multi-year study and the matched original pilot diagnostic."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

from .panel import ROOT, bounded, run_panel
from .replay import comparisons, run, summarize, table
from .store import Ledger, canonical


def pilot():
    book = Ledger()
    rows = run(book)["equities"]
    book.db.close()
    for r in rows:
        r["bounded"] = bounded(r["base"], r["forecast_delta"])
    windows = comparisons(rows, ("base", "score", "bounded"), "excess_pp", "symbol")
    return rows, windows, summarize(windows)


def switches(windows):
    by_day = {}
    for w in windows:
        by_day.setdefault(w["cutoff"], {})[w["signal"]] = w
    results = []
    for day, group in by_day.items():
        for original, new in (
            ("base", "legacy"),
            ("base", "bounded"),
            ("base", "revised"),
            ("adaptive_base", "adaptive"),
        ):
            before, after = group[original], group[new]
            results.append(
                {
                    "cutoff": day,
                    "control": original,
                    "variant": new,
                    "from": before["leaders"],
                    "to": after["leaders"],
                    "changed": before["leaders"] != after["leaders"],
                    "impact_pp": after["top_pp"] - before["top_pp"],
                }
            )
    return results


def study():
    out = run_panel()
    out["pilot_cases"], out["pilot_windows"], out["pilot_summary"] = pilot()
    out["switches"] = switches(out["windows"])
    out["weights"] = [
        {
            "cutoff": rec["cutoff"],
            "prior_windows": rec["training_windows"],
            "through": rec.get("training_through"),
            **rec.get("weights", {}).get("adaptive", {}),
        }
        for rec in out["decisions"].values()
    ]
    return out


def report(out):
    def scores(k):
        return table(
            out[k],
            {
                "signal": "Signal",
                "windows": "Windows",
                "cases": "Cases",
                "top_return_pct": "Top %",
                "auto_pct": "Index %",
                "top_pp": "Excess pp",
                "vs_cohort_pp": "vs basket pp",
                "positive": "Wins",
                "rank_ic": "Rank IC",
            },
        )

    def errors(k):
        return table(
            out[k],
            {
                "method": "Estimate",
                "cases": "Cases",
                "growth_mae_pp": "Growth MAE pp",
                "margin_mae_pp": "Margin MAE pp",
            },
        )

    years = []
    for y in sorted({r["year"] for r in out["yearly"]}):
        rows = [x for x in out["yearly"] if x["year"] == y]
        years.append(
            {
                "year": y,
                "windows": rows[0]["windows"],
                "cases": rows[0]["cases"],
                **{r["signal"]: r["top_pp"] for r in rows},
            }
        )
    changed = [x for x in out["switches"] if x["changed"] and x["variant"] == "legacy"]
    post = [
        w["top_pp"]
        for w in out["windows"]
        if w["signal"] == "adaptive" and w["cutoff"] >= "2023-04"
    ]
    # Two-sided 95% t interval for 15 window means, descriptive only.
    width = 2.145 * stdev(post) / len(post) ** 0.5
    outside = [
        w["top_pp"]
        for w in out["windows"]
        if w["signal"] == "adaptive" and w["cutoff"] >= "2023-04" and w["cutoff"][:4] != "2025"
    ]
    return f"""# CMIS | Indian auto equities, April 2021 – October 2026

All figures come from the local evidence bundle. See [methodology](methodology.md) for coverage, assumptions, and changes from the passenger-car study. Returns are arithmetic means of 20-session gross price changes. Excess is measured against the simultaneous Nifty Auto open-to-close change. One date counts once, regardless of the number of issuers.

## Why three windows originally?

The pilot required complete information for its three separate model lines, a prior comparable filing, a future announcement and a 20-session price window ending within 2025. January needed late-2024 product evidence. The 2025 December quarter reported in 2026. That left the April, July and October decisions.

{scores("pilot_summary")}

In April, Swift dispatches grew 12.83% YoY while Scorpio fell 8.17%. The model projected growth changes of +1.63 pp for Maruti and −1.02 pp for M&M. Actual changes from carry were −9.30 and +2.65 pp. The 20% percentile overlay awarded Maruti 10 more points than M&M, overcoming a weighted base lead of 7.00. Maruti won 61 to 58. Its 10.06% return trailed M&M's 18.21%. This one substitution explains the full 2.715 pp reduction in average return. The cap restores M&M in this known example. The original control and enhanced scores are preserved.

## Expanded universe, all matched dates

{scores("summary")}

{errors("accuracy")}

The early rebound from the 2020 sales collapse magnifies absolute growth errors. The average includes those observations. The much smaller post-warm-up errors below are from a different period.

## After eight initial windows, April 2023 onward

{scores("after_warmup")}

{errors("errors_after_warmup")}

The adaptive methods were designed after inspecting the fixed-rule results. Their calibration uses only earlier completed windows. On the corrected exchange calendar, the forecast changed one winner in January 2026. This single change accounts for the difference between the two adaptive variants. See the [cost and stability study](../stability/results.md) for the calendar reconciliation, transaction costs and sensitivity to the top pick.

The adaptive mean excess was {mean(post):+.3f} pp. An illustrative 95% t interval treating windows as independent runs from {mean(post) - width:+.3f} to {mean(post) + width:+.3f} pp. Excluding 2025 leaves {mean(outside):+.3f} pp. These estimates ignore model selection and time dependence. Results do not establish a reliable edge.

## Annual excess in percentage points

{table(years, {"year": "Year", "windows": "Windows", "cases": "Cases", "base": "Base", "legacy": "Legacy", "bounded": "Cap only", "revised": "Revised", "adaptive": "Adaptive", "swot": "Efficiency gap"})}

## Legacy changes to the top pick

{table(changed, {"cutoff": "Decision", "from": "Base", "to": "Legacy", "impact_pp": "Impact pp"})}

The forecast can improve the ordering of lower-ranked stocks while making the first choice worse. See [all changes](switches.csv), [raw observations](cases.csv), [decision weights](weights.csv), [yearly errors](annual_errors.csv), [yearly signal results](yearly.csv) and [excluded cases](excluded.csv).
"""


def export(out, path):
    path.mkdir(exist_ok=True, parents=True)
    for name, rows in out.items():
        if name == "decisions":
            (path / "decisions.json").write_text(canonical(rows) + "\n", encoding="utf8")
        else:
            with (path / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=sorted(set().union(*(row.keys() for row in rows))),
                    lineterminator="\n",
                )
                writer.writeheader()
                writer.writerows(rows)
    (path / "results.md").write_text(report(out), encoding="utf8")
    method = ROOT.parents[2] / "docs" / "auto" / "methodology.md"
    if method.exists() and method.resolve() != (path / method.name).resolve():
        (path / method.name).write_bytes(method.read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(".cmis/auto"))
    args = parser.parse_args()
    data = study()
    export(data, args.out)
    print(json.dumps({k: data[k] for k in ("summary", "accuracy", "after_warmup")}, indent=2))
