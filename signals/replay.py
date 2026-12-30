"""Run with python -m signals.replay. No network or provider keys are required."""

import argparse
import csv
import json
import shutil
from pathlib import Path
from statistics import mean

from .score import CYCLES, Evidence, correlation, equity, growth, ratios, vehicle
from .store import AS_OF, DATA, VERSION, Ledger, canonical, month_end

RANKS = (
    "issuer_score",
    "peer",
    "swot",
    "catalyst",
    "intelligence",
    "momentum",
    "financials",
    "financials_swot",
    "base",
    "forecast",
    "score",
    "equal_weights",
)
METHODS = ("carry", "company", "cmis")


def equity_outcomes(record, facts, sessions):
    day = record["cutoff"]
    idx = sessions.index(day)
    entry, exit_day = sessions[idx + 1], sessions[idx + 20]
    if exit_day > "2025-12-31":
        raise ValueError("Window exceeds evaluation year")
    ev = Evidence(facts)

    def price_return(name):
        return growth(
            ev.get("quote", name, exit_day)["close"], ev.get("quote", name, entry)["open"]
        )

    benchmark = price_return("Nifty Auto")
    measured = []
    for decision in record["rows"]:
        r = decision.copy()
        key = "filing/" + r["issuer"] + "/" + r["target"]
        filing = facts[key]
        if entry >= filing["release"] or filing["values"]["scope"] != r["scope"]:
            raise ValueError("Ineligible entry date or scope for " + key)
        if r["issuer"] == "TATA" and exit_day >= "2025-10-01":
            raise ValueError("Incompatible Tata exposure")
        actual = ratios(filing["values"])
        r.update(
            entry=entry,
            exit=exit_day,
            released=filing["release"],
            actual_growth=actual[0],
            actual_margin=actual[1],
            return_pct=price_return(r["symbol"]),
            auto_pct=benchmark,
        )
        r["excess_pp"] = r["return_pct"] - benchmark
        for target in ("growth", "margin"):
            for method in METHODS:
                field = method + "_" + target
                r[field + "_ae"] = abs(r[field] - r["actual_" + target])
        measured.append(r)
    cohort = mean(r["return_pct"] for r in measured)
    for r in measured:
        r.update(cohort_pct=cohort, vs_cohort_pp=r["return_pct"] - cohort)
    return measured


def product_outcomes(record, facts, today, kind="registration"):
    cutoff = record["cutoff"]
    months = [month_end(cutoff, i) for i in (1, 2, 3)]
    ev = Evidence(facts)
    rows = []
    for decision in record["rows"]:
        r = decision.copy()
        r.update(start=months[0][:7], end=months[-1][:7], status="pending")
        if today >= months[-1]:
            try:
                outcome = ev.shares(kind, months)
            except (KeyError, ValueError):
                r["status"] = "missing"
            else:
                r.update(
                    status="published",
                    future_share=outcome[r["model"]],
                    published=max(v["release"] for v in ev.used.values()),
                )
                if "trailing_share" in r:
                    r["change_pp"] = r["future_share"] - r["trailing_share"]
                else:
                    r["status"] = "missing baseline"
        rows.append(r)
    return rows


def comparisons(rows, keys, field, identity):
    results = []
    for day in sorted({r["cutoff"] for r in rows}):
        sample = [r for r in rows if r["cutoff"] == day]
        for key in keys:
            if any(field not in r or key not in r for r in sample):
                continue
            best = max(r[key] for r in sample)
            top = [r for r in sample if abs(r[key] - best) < 1e-9]
            result = {
                "cutoff": day,
                "signal": key,
                "n": len(sample),
                "leaders": " / ".join(r[identity] for r in top),
                "rank_ic": correlation(sample, key, field),
                "top_pp": mean(r[field] for r in top),
            }
            if field == "excess_pp":
                result.update(
                    top_return_pct=mean(r["return_pct"] for r in top),
                    auto_pct=sample[0]["auto_pct"],
                    vs_cohort_pp=mean(r["vs_cohort_pp"] for r in top),
                )
            results.append(result)
    return results


def summarize(windows):
    out = []
    for key in dict.fromkeys(r["signal"] for r in windows):
        subset = [r for r in windows if r["signal"] == key]
        means = {}
        for field in ("rank_ic", "top_pp", "top_return_pct", "auto_pct", "vs_cohort_pp"):
            vals = [r[field] for r in subset if r.get(field) is not None]
            if vals:
                means[field] = mean(vals)
        out.append(
            dict(
                signal=key,
                windows=len(subset),
                cases=sum(r["n"] for r in subset),
                positive=sum(r["top_pp"] > 0 for r in subset),
                low_pp=min(r["top_pp"] for r in subset),
                high_pp=max(r["top_pp"] for r in subset),
                **means,
            )
        )
    return out


def accuracy(rows):
    return (
        [
            dict(
                method=m,
                cases=len(rows),
                **{
                    t + "_mae_pp": mean(r[f"{m}_{t}_ae"] for r in rows)
                    for t in ("growth", "margin")
                },
            )
            for m in METHODS
        ]
        if rows
        else []
    )


def run(book):
    sessions = (DATA / "sessions.txt").read_text().split()
    exclusions = []
    hashes = set()
    for cutoff in CYCLES:
        rows, inputs, missing = equity(book.snapshot(cutoff, historical=True), cutoff, sessions)
        exclusions.extend({"cutoff": cutoff, "reason": x} for x in missing)
        if rows:
            hashes.add(book.freeze("equity", cutoff, rows, inputs))
    for month in range(4, 10):
        day = month_end(f"2025-{month:02}-01")
        try:
            rows, inputs = vehicle(book.snapshot(day, historical=True), day, proxy=True)
        except (KeyError, ValueError) as exc:
            exclusions.append({"cutoff": day, "reason": f"Incomplete dispatch history {exc}"})
            continue
        hashes.add(book.freeze("dispatch", day, rows, inputs))
    rows, inputs = vehicle(book.snapshot(AS_OF), AS_OF)
    hashes.add(book.freeze("ownership", AS_OF, rows, inputs))
    # Evaluate serialized decisions only after all vintages have been archived.
    records = {h: rec for h, rec in book.archived() if h in hashes}
    stocks, vehicles, ownership = [], [], []
    actuals = book.snapshot(AS_OF, first_release=True)
    for h, record in records.items():
        study = record["study"]
        if study == "equity":
            try:
                cases = equity_outcomes(record, actuals, sessions)
            except (KeyError, ValueError) as exc:
                exclusions.append({"cutoff": record["cutoff"], "reason": f"Unmatched cohort {exc}"})
                continue
            stocks.extend(dict(r, freeze=h) for r in cases)
        elif study == "dispatch":
            cases = product_outcomes(record, actuals, AS_OF, "dispatch")
            vehicles.extend(dict(r, freeze=h) for r in cases)
        else:
            ownership.extend(dict(r, freeze=h) for r in product_outcomes(record, actuals, AS_OF))
    equity_windows = comparisons(stocks, RANKS, "excess_pp", "symbol")
    dispatch_windows = comparisons(vehicles, ("trailing_share", "score"), "change_pp", "model")
    return {
        "equities": stocks,
        "dispatch": vehicles,
        "ownership": ownership,
        "exclusions": exclusions,
        "equity_windows": equity_windows,
        "dispatch_windows": dispatch_windows,
        "equity_summary": summarize(equity_windows),
        "dispatch_summary": summarize(dispatch_windows),
        "forecast_accuracy": accuracy(stocks),
        "decisions": records,
    }


def table(rows, fields):
    def fmt(x):
        return f"{x:.3f}" if isinstance(x, float) else str(x)

    return "\n".join(
        [
            "| " + " | ".join(fields.values()) + " |",
            "|" + "---|" * len(fields),
            *["| " + " | ".join(fmt(r.get(k, "–")) for k in fields) + " |" for r in rows],
        ]
    )


def report(data):
    def tab(key, **fields):
        return table(data[key], fields)

    return f"""# CMIS · Indian passenger vehicles | {VERSION}

Reconstructed on {AS_OF}. These are historical calculations. No trades were placed.
See [study design and source checks](methodology.md) for eligibility and definitions.
The accompanying CSVs contain unrounded [issuer cases](equities.csv),
[model cases](dispatch.csv), [equity windows](equity_windows.csv) and [ownership inputs](ownership.csv).

## Earnings released during 2025

Mean absolute errors in percentage points on identical consolidated issuer-quarters.

{tab("forecast_accuracy", method="Estimate", cases="Cases", growth_mae_pp="Revenue growth MAE", margin_mae_pp="PBT margin MAE")}

{tab("equities", cutoff="Cutoff IST", symbol="Issuer", released="Release", carry_growth="Carry %", company_growth="Own %", cmis_growth="CMIS %", actual_growth="Growth %", carry_margin="Carry %", company_margin="Own %", cmis_margin="CMIS %", actual_margin="Margin %")}

## Equity selection

The score row includes the forecast. Base excludes it. Each window has equal weight.
Top return and Nifty Auto are gross price changes from next open to session 20 close.
Excess is the difference in percentage points. The range shows individual window excess.
Positive counts wins over the index. IC is mean within-window Spearman correlation.

{tab("equity_summary", signal="Signal", windows="Windows", cases="Cases", top_return_pct="Top %", auto_pct="Auto %", top_pp="Excess pp", vs_cohort_pp="vs basket pp", positive="Positive", rank_ic="IC", low_pp="Min pp", high_pp="Max pp")}

### Forecast-enhanced shortlist

{table([x for x in data["equity_windows"] if x["signal"] == "score"], {"cutoff": "Cutoff", "leaders": "Top", "top_return_pct": "Return %", "auto_pct": "Auto %", "top_pp": "Excess pp", "rank_ic": "IC"})}

### Exclusions

{tab("exclusions", cutoff="Cutoff", reason="Reason")}

## India dealer dispatches in 2025

Wholesale volumes cover all variants of the four nameplates. Six overlapping tests use
the last three published months and the next three complete calendar months.
The score ranks recent share changes. Positive counts top picks gaining share.
December units were published in January 2026 and used only as outcomes.

{tab("dispatch_summary", signal="Signal", windows="Windows", cases="Cases", top_pp="Top change pp", positive="Positive", rank_ic="IC", low_pp="Min pp", high_pp="Max pp")}

{tab("dispatch_windows", cutoff="Cutoff", signal="Signal", leaders="Top", top_pp="Share change pp", rank_ic="IC")}

## Bengaluru ownership estimates on {AS_OF}

Petrol manuals, three years at 10,000 km per year. City on-road estimates and
directory counts are local. Scheduled costs are India-level estimates.
The Nexon calculation uses annual service deadlines and two paid minor visits.
The partial score retains 50% of the planned weight and rescales it to 100.

{tab("ownership", model="Model", trim="Trim", price_inr="On road INR", service_inr="Service INR", listings="Listings", km="Warranty km", score="Score", without_service="Price only", status="Registration window")}

There are zero matched Bengaluru first-registration windows and zero historical
service ablations. No retail prediction or maintenance lift is established.
Three earnings windows and overlapping vehicle periods provide descriptive evidence only.
"""


def export(data, directory):
    directory.mkdir(exist_ok=True, parents=True)
    method = Path(__file__).resolve().parents[1] / "docs" / "signals" / "methodology.md"
    if method.is_file() and method.resolve() != (directory / method.name).resolve():
        shutil.copyfile(method, directory / method.name)
    for name in ("sources.json", "evidence.jsonl", "sessions.txt"):
        if (directory / name).resolve() != (DATA / name).resolve():
            shutil.copyfile(DATA / name, directory / name)
    for name, rows in data.items():
        if name == "decisions":
            (directory / "decisions.json").write_text(canonical(rows) + "\n", encoding="utf8")
        else:
            with (directory / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=sorted(set().union(*(r.keys() for r in rows))),
                    lineterminator="\n",
                )
                writer.writeheader()
                writer.writerows(rows)
    (directory / "results.md").write_text(report(data), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(".cmis/replay"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    ledger = Ledger(args.out / "evidence.sqlite")
    results = run(ledger)
    export(results, args.out)
    print(
        json.dumps(
            {k: results[k] for k in ("forecast_accuracy", "dispatch_summary", "equity_summary")},
            indent=2,
        )
    )
