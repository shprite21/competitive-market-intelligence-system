"""Replay portfolio construction separately from the frozen issuer scores."""

import argparse
import csv
from pathlib import Path
from statistics import mean, median, stdev

from .execution import execute
from .panel import ROOT, SIGNALS, Panel, run_panel
from .store import digest

BUDGET = 100_000
SCENARIOS = (0, 5, 10, 25, 50)
SPECIAL = ["2023-11-12", "2024-01-20", "2024-03-02", "2024-05-18", "2026-02-01", "2026-11-08"]
EXTRA = ("equal", "close_call", "two", "three", "regime", "tilted")


def sector_prices(panel):
    with (ROOT / "sector.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    if [r["day"] for r in rows] != panel.days or any(
        r["source"] not in panel.sources or float(r["close"]) <= 0 for r in rows
    ):
        raise ValueError("Invalid sector history")
    return [float(r["close"]) for r in rows]


def state(panel, prices, cutoff):
    i = panel.days.index(cutoff)
    if i < 252:
        raise ValueError("Need a year of sector prices")
    history = prices[i - 252 : i + 1]
    changes = [100 * (b / a - 1) for a, b in zip(history, history[1:], strict=False)]
    trend = 100 * (history[-1] / history[-61] - 1)
    recent, baseline = stdev(changes[-20:]), stdev(changes)
    return {
        "trend_pct": trend,
        "vol20": recent,
        "vol252": baseline,
        "direction": "falling" if trend < 0 else "rising",
        "volatility": "higher" if recent > baseline else "calmer",
        "regime": "stress" if trend < 0 or recent > baseline else "normal",
        "history_from": panel.days[i - 252],
        "history_hash": digest(history),
    }


def selections(rows, regime):
    ranked = sorted(rows, key=lambda r: (-r["adaptive"], r["symbol"]))

    def top(n):
        return tuple(r["symbol"] for r in ranked if r["adaptive"] >= ranked[n - 1]["adaptive"])

    picks = {}
    for key in SIGNALS:
        best = max(r[key] for r in rows)
        picks[key] = tuple(r["symbol"] for r in ranked if r[key] == best)
    gap = ranked[0]["adaptive"] - ranked[1]["adaptive"]
    picks.update(
        equal=top(len(rows)),
        close_call=top(2 if gap <= 5 else 1),
        two=top(2),
        three=top(3),
        regime=top(3 if regime == "stress" else 2),
        tilted=top(3),
    )
    return picks, gap


def allocations(signal, picks, capital=BUDGET):
    # A quarter each for the top three plus another quarter for the winner.
    # Split both components equally across their eligible names including ties.
    names = picks[signal]
    if signal != "tilted":
        return {s: capital / len(names) for s in names}
    weights = dict.fromkeys(names, 0.0)
    for group, mass in (("adaptive", 0.25), ("three", 0.75)):
        for s in picks[group]:
            weights[s] += capital * mass / len(picks[group])
    return weights


def portfolio(orders):
    def pct(key):
        return sum(r[key] for r in orders) * 100 / BUDGET

    return {
        "whole_pct": pct("gross"),
        "fee_pp": pct("fees"),
        "slip_pp": pct("slippage"),
        "drag_pp": pct("fees") + pct("slippage"),
        "net_pct": pct("net"),
        "cash_pct": pct("idle"),
    }


def aggregate(sample):
    excess = [r["net_pp"] for r in sample]
    return dict(
        windows=len(sample),
        wins=sum(x > 0 for x in excess),
        **{
            k: mean(r[k] for r in sample)
            for k in (
                "whole_pct",
                "fee_pp",
                "slip_pp",
                "drag_pp",
                "net_pct",
                "auto_pct",
                "net_pp",
                "basket_pp",
            )
        },
        median_pp=median(excess),
        worst_pp=min(excess),
        best_pp=max(excess),
        dispersion_pp=stdev(excess) if len(sample) > 1 else None,
        worst_return_pct=min(r["net_pct"] for r in sample),
        drop_best_pp=mean(sorted(excess)[:-1]) if len(sample) > 1 else None,
    )


def previous_panel():
    old = Panel()
    old.days = sorted((set(old.days) - set(SPECIAL)) | {"2026-01-15"})
    return run_panel(old)


def stability(data=None):
    panel = Panel()
    prices = sector_prices(panel)
    data = run_panel(panel) if data is None else data
    old = previous_panel()
    orders, windows, audit = [], [], []
    for key, rec in data["decisions"].items():
        day = rec["cutoff"]
        env = state(panel, prices, day)
        picks, gap = selections(rec["rows"], env["regime"])
        common = dict(cutoff=day, freeze=key, active=rec["training_windows"] >= 8, **env)
        prior = next(x for x in old["decisions"].values() if x["cutoff"] == day)
        prior_picks, prior_gap = selections(prior["rows"], env["regime"])
        current = next(x for x in data["cases"] if x["freeze"] == key)
        entry, end = current["entry"], current["exit"]

        def gross(d, signal="adaptive", cutoff=day):
            return next(
                w["top_pp"] for w in d["windows"] if w["cutoff"] == cutoff and w["signal"] == signal
            )

        leader = next(r for r in rec["rows"] if r["symbol"] == picks["adaptive"][0])
        audit.append(
            dict(
                **common,
                old_exit=next(r["exit"] for r in old["cases"] if r["cutoff"] == day),
                exit=end,
                old_pick="+".join(prior_picks["adaptive"]),
                pick="+".join(picks["adaptive"]),
                old_gap=prior_gap,
                gap=gap,
                old_pp=gross(old),
                corrected_pp=gross(data),
                without_forecast_pp=gross(data, "adaptive_base"),
                efficiency_weight=rec.get("weights", {}).get("adaptive", {}).get("swot", 0.20),
                efficiency_rank=leader["swot"],
                peer_rank=leader["peer"],
                trend_rank=leader["trend"],
            )
        )
        old_case = next(r for r in old["cases"] if r["cutoff"] == day)
        for variant in ("adaptive", "tilted"):
            historical = [
                execute(panel, s, old_case["entry"], old_case["exit"], budget, 5)
                for s, budget in allocations(variant, prior_picks).items()
            ]
            audit[-1]["old_" + variant + "_net_pp"] = (
                portfolio(historical)["net_pct"] - old_case["auto_pct"]
            )
        for bps in SCENARIOS:
            results = {}
            for signal in picks:
                meta = {"cutoff": day, "signal": signal, "bps": bps}
                trades = [
                    execute(panel, s, entry, end, budget, bps)
                    for s, budget in allocations(signal, picks).items()
                ]
                orders.extend(dict(**meta, **t) for t in trades)
                results[signal] = portfolio(trades)
            for signal, m in results.items():
                windows.append(
                    dict(
                        **common,
                        signal=signal,
                        bps=bps,
                        entry=entry,
                        exit=end,
                        stocks="+".join(picks[signal]),
                        **m,
                        auto_pct=current["auto_pct"],
                        net_pp=m["net_pct"] - current["auto_pct"],
                        basket_pp=m["net_pct"] - results["equal"]["net_pct"],
                    )
                )
    summary, groups = [], []
    for bps in SCENARIOS:
        for signal in SIGNALS + EXTRA:
            full = [r for r in windows if r["signal"] == signal and r["bps"] == bps]
            rows = [r for r in full if r["active"]]
            for period, sample in (("all", full), ("active", rows)):
                summary.append(dict(signal=signal, bps=bps, period=period, **aggregate(sample)))
            for field in ("year", "regime", "direction", "volatility", "exclusion"):
                split = {}
                for r in rows:
                    if field == "exclusion":
                        for drop in ("2025", "2026-01"):
                            if not r["cutoff"].startswith(drop):
                                split.setdefault("omit " + drop, []).append(r)
                        if not r["cutoff"].startswith(("2025", "2026-01")):
                            split.setdefault("omit 2025 and Jan 2026", []).append(r)
                    else:
                        group = r["cutoff"][:4] if field == "year" else r[field]
                        split.setdefault(group, []).append(r)
                for group, sample in split.items():
                    groups.append(
                        dict(signal=signal, bps=bps, field=field, group=group, **aggregate(sample))
                    )
    return {
        "summary": summary,
        "groups": groups,
        "windows": windows,
        "orders": orders,
        "audit": audit,
    }


def export(out, path):
    from .stability_report import report

    path.mkdir(exist_ok=True, parents=True)
    for name, rows in out.items():
        with (path / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    (path / "results.md").write_text(report(out), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path(".cmis/stability"))
    export(stability(), parser.parse_args().out)
