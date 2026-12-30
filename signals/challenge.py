"""Compare two one-stock rankings on quarterly development and unseen inter-quarter outcomes."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

from .conditional import FACTORS, VERSION, conditional_weights, rank
from .execution import execute
from .panel import INDEX, Panel, adaptive_scores, run_panel
from .score import correlation, growth
from .stability import BUDGET, SCENARIOS, sector_prices, state
from .store import DATA, canonical, digest

ROOT = DATA / "challenge"
MODELS = ("adaptive", "conditional")


def load_tape(panel):
    manifest = json.loads((ROOT / "sources.json").read_text())
    with (ROOT / "quotes.csv").open(encoding="utf8") as file:
        quotes = list(csv.DictReader(file))
    seen = set()
    for r in quotes:
        key = r["ticker"], r["day"]
        if (
            key in seen
            or r["source"] not in manifest
            or min(float(r["open"]), float(r["close"])) <= 0
        ):
            raise ValueError(f"Invalid price {key}")
        if key in panel.quotes and any(
            float(r[k]) != float(panel.quotes[key][k]) for k in ("open", "close")
        ):
            raise ValueError(f"Inconsistent tape {key}")
        seen.add(key)
        panel.quotes[key] = r
    panel.sources.update(manifest)


def decide(panel, prices, source, archive, history, sample):
    day = source["cutoff"]
    if sample == "holdout":
        day = panel.days[panel.days.index(day) + 21]
    i = panel.days.index(day)
    env = state(panel, prices, day)
    rows = []
    for row in source["rows"]:
        sym = row["symbol"]
        features = {"symbol": sym, **{k: row[k] for k in FACTORS}}
        if sample == "holdout":
            old = panel.days[i - 20]
            start = panel.quotes[sym, old]
            finish = panel.quotes[sym, day]
            bonus = 2 if sym == "ASHOKLEY" and old < "2025-07-16" <= day else 1
            features.update(
                momentum=growth(float(finish["close"]) * bonus, float(start["close"])),
                price_from=old,
                price_sources=[start["source"], finish["source"]],
            )
        rows.append(features)
    rec = {
        "version": VERSION,
        "sample": sample,
        "cutoff": day,
        "issuer_cutoff": source["cutoff"],
        "inputs": archive,
        "state": env,
        "rows": rows,
    }
    adaptive_scores(rec, [w for _, w in history])
    weights, stats = conditional_weights(history, env, day)
    rec["weights"]["conditional"] = weights
    rec["diagnostics"] = stats
    predictions = rank(rows, weights)
    for row in rows:
        row["conditional"] = predictions[row["symbol"]]
    rec["picks"] = {k: min(rows, key=lambda r: (-r[k], r["symbol"]))["symbol"] for k in MODELS}
    return rec


def freeze(panel, data):
    prices = sector_prices(panel)
    frozen = {}
    history = []
    for h, source in data["decisions"].items():
        day = source["cutoff"]
        idx = panel.days.index(day)
        if len(history) >= 8:
            rec = decide(panel, prices, source, h, history, "development")
            frozen[digest(rec)] = rec
        rows = [r for r in data["cases"] if r["freeze"] == h]
        history.append((state(panel, prices, day), rows))
        if len(history) >= 8 and idx + 41 < len(panel.days):
            rec = decide(panel, prices, source, h, history, "holdout")
            frozen[digest(rec)] = rec
    return frozen


def evaluate(panel, frozen):
    windows, orders, cases = [], [], []
    for key, rec in frozen.items():
        if digest(rec) != key:
            raise ValueError("Changed decision")
        day = rec["cutoff"]
        i = panel.days.index(day)
        entry, end = panel.days[i + 1], panel.days[i + 20]
        meta = {
            "sample": rec["sample"],
            "cutoff": day,
            "freeze": key,
            "regime": rec["state"]["regime"],
        }
        auto = growth(
            float(panel.quotes[INDEX, end]["close"]), float(panel.quotes[INDEX, entry]["open"])
        )
        outcomes = []
        for row in rec["rows"]:
            trade = execute(panel, row["symbol"], entry, end, BUDGET, 0)
            gross = growth(trade["sell"] * (trade["sold"] / trade["qty"]), trade["buy"])
            outcomes.append(
                dict(**meta, **row, entry=entry, exit=end, return_pct=gross, excess_pp=gross - auto)
            )
        cases.extend(outcomes)
        ic = {m: correlation(outcomes, m, "excess_pp") for m in MODELS}
        for bps in SCENARIOS:
            r = dict(
                **meta,
                entry=entry,
                exit=end,
                bps=bps,
                auto_pct=auto,
                training_windows=rec["training_windows"],
                changed=rec["picks"]["adaptive"] != rec["picks"]["conditional"],
            )
            for model in MODELS:
                sym = rec["picks"][model]
                trade = execute(panel, sym, entry, end, BUDGET, bps)
                orders.append(dict(**meta, model=model, bps=bps, **trade))
                r[model] = sym
                r[model + "_ic"] = ic[model]
                r[model + "_pct"] = 100 * trade["net"] / BUDGET
                r[model + "_pp"] = r[model + "_pct"] - auto
                r[model + "_cost"] = 100 * (trade["fees"] + trade["slippage"]) / BUDGET
            r["delta_pp"] = r["conditional_pp"] - r["adaptive_pp"]
            windows.append(r)
    return windows, orders, cases


def summarize(windows):
    summary = []
    for sample in ("development", "holdout"):
        for bps in SCENARIOS:
            rows = [r for r in windows if r["sample"] == sample and r["bps"] == bps]
            groups = {"all": rows}
            for r in rows:
                for group in (r["cutoff"][:4], r["regime"]):
                    groups.setdefault(group, []).append(r)
            for group, items in groups.items():
                for model in MODELS:
                    xs = [r[model + "_pp"] for r in items]
                    delta = [r["delta_pp"] for r in items]
                    n = len(xs)
                    summary.append(
                        {
                            "sample": sample,
                            "group": group,
                            "bps": bps,
                            "model": model,
                            "windows": n,
                            "net_pct": mean(r[model + "_pct"] for r in items),
                            "index_pct": mean(r["auto_pct"] for r in items),
                            "net_pp": mean(xs),
                            "cost_pp": mean(r[model + "_cost"] for r in items),
                            "ic": mean(
                                r[model + "_ic"] for r in items if r[model + "_ic"] is not None
                            ),
                            "wins": sum(x > 0 for x in xs),
                            "worst_pp": min(xs),
                            "sd_pp": stdev(xs) if n > 1 else None,
                            "switched": sum(r["changed"] for r in items),
                            "better": sum(x > 0 for x in delta),
                            "delta_pp": mean(delta),
                            "drop_best_delta_pp": mean(sorted(delta)[:-1]) if n > 1 else None,
                        }
                    )
    return summary


def challenge(data=None):
    panel = Panel()
    if data is None:
        data = run_panel(panel)
    load_tape(panel)
    frozen = freeze(panel, data)
    windows, orders, cases = evaluate(panel, frozen)
    return {
        "decisions": frozen,
        "windows": windows,
        "orders": orders,
        "cases": cases,
        "summary": summarize(windows),
    }


def export(out, path):
    path.mkdir(exist_ok=True, parents=True)
    for name, rows in out.items():
        if name == "decisions":
            (path / "decisions.json").write_text(canonical(rows) + "\n", encoding="utf8")
            continue
        with (path / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
            wr = csv.DictWriter(
                f, fieldnames=sorted(set().union(*(r.keys() for r in rows))), lineterminator="\n"
            )
            wr.writeheader()
            wr.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path(".cmis/challenge"))
    export(challenge(), parser.parse_args().out)
