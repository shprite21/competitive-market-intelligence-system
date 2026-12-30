"""Multi-year auto manufacturing study. No network, estimation on future labels or live orders."""

import csv
import json
from collections import Counter
from math import tanh
from statistics import mean, median

from .replay import accuracy, comparisons, summarize
from .score import clip, correlation, growth, percentile
from .store import DATA, digest, month_end

ROOT = DATA / "auto"
VERSION = "auto-2.1"
INDEX = "Nifty Auto"
SIGNALS = (
    "issuer_score",
    "peer",
    "swot",
    "momentum",
    "retail_growth",
    "share_change",
    "financials",
    "base",
    "legacy",
    "bounded",
    "revision",
    "revised",
    "adaptive_base",
    "adaptive",
)
# Comparability screen fixed for all variants. A target date is a quarter end.
UNIVERSE = {
    "MARUTI": ("2021-03", "2026-09"),
    "M&M": ("2022-06", "2026-09"),
    "TATAMOTORS": ("2021-03", "2024-12"),
    "HYUNDAI": ("2025-03", "2026-09"),
    "HEROMOTOCO": ("2021-03", "2026-09"),
    "EICHERMOT": ("2021-03", "2026-09"),
    "BAJAJ-AUTO": ("2021-03", "2025-09"),
    "TVSMOTOR": ("2021-03", "2026-09"),
    "ASHOKLEY": ("2021-03", "2026-09"),
    "ESCORTS": ("2021-03", "2024-09"),
    "FORCEMOT": ("2025-06", "2026-09"),
}


def eligible(ticker, target):
    start, end = UNIVERSE[ticker]
    if not start <= target[:7] <= end:
        return "Outside comparable consolidated series"
    if ticker in ("ASHOKLEY", "BAJAJ-AUTO") and target == "2022-06-30":
        return "June 2022 original unavailable"
    if ticker == "M&M" and target == "2022-12-31":
        return "Year-ago filing unavailable"
    if ticker == "TVSMOTOR" and "2025-03" <= target[:7] <= "2026-06":
        return "Discontinued activity in comparison chain"
    return None


def read_table(name, key):
    with (ROOT / f"{name}.csv").open(encoding="utf8") as file:
        entries = list(csv.DictReader(file))
    rows = {(r["ticker"], r[key]): r for r in entries}
    if len(rows) != len(entries):
        raise ValueError("Duplicated observations")
    return rows


class Panel:
    def __init__(self):
        self.filings = read_table("filings", "period")
        self.retail = read_table("retail", "period")
        self.quotes = read_table("quotes", "day")
        self.days = (ROOT / "sessions.txt").read_text().split()
        if self.days != sorted(set(self.days)):
            raise ValueError("Unordered trading dates")
        self.sources = json.loads((ROOT / "sources.json").read_text(encoding="utf8"))
        for table in (self.filings, self.retail, self.quotes):
            if any(r["source"] not in self.sources for r in table.values()):
                raise ValueError("Unknown evidence source")
        # Signed quarterly comparatives from the pilot supplement Hyundai's post-IPO history.
        self.signed = {}
        for line in (DATA / "evidence.jsonl").read_text(encoding="utf8").splitlines():
            f = json.loads(line)
            if f["kind"] == "filing" and f["entity"] == "HYUNDAI":
                self.signed[f["period"]] = f

    def window(self, target):
        first = month_end(target, 1)[:7] + "-11"
        i = next(i for i, d in enumerate(self.days) if d >= first)
        return tuple(self.days[i + k] for k in (-20, 0, 1, 20))

    def filing(self, sym, period, asof, used):
        r = self.filings[sym, period]
        if not period < r["board"] <= r["release"] <= asof or float(r["discontinued"]) != 0:
            raise KeyError("Noncomparable or unreleased " + period)
        used["filing/" + sym + "/" + period] = r
        return r

    def ratios(self, sym, period, asof, used):
        r = self.filing(sym, period, asof, used)
        rev = float(r["revenue"])
        if sym == "HYUNDAI" and period in self.signed:
            base = self.signed[period]
            if base["release"] > asof:
                raise KeyError("Unreleased comparative")
            used[base["id"] + "/prior"] = base
            prior = base["values"]["year_ago_cr"]
        else:
            prior = float(self.filing(sym, month_end(period, -12), asof, used)["revenue"])
        # Consolidated profit including minority interests. Do not mistake the pre-associate
        # XBRL field for reported earnings before tax.
        return growth(rev, prior), 100 * (float(r["profit"]) + float(r["tax"])) / rev

    def features(self, ticker, target, day, old, used):
        last = month_end(target, -3)
        if ticker != "HYUNDAI" or target > "2025-09-30":
            self.filing(ticker, month_end(target, -12), day, used)
        g, m = self.ratios(ticker, last, day, used)
        v = self.retail[ticker, target]
        if not target < v["release"] < day:
            raise KeyError("Retail release timing")
        used[f"retail/{ticker}/{target}"] = v

        def efficiency(period):
            r = self.filing(ticker, period, day, used)
            return 100 * (1 - float(r["expenses"]) / float(r["revenue"]))

        change = efficiency(last) - efficiency(month_end(target, -6))
        for d in (old, day):
            used[f"quote/{ticker}/{d}"] = self.quotes[ticker, d]
        momentum = growth(
            float(self.quotes[ticker, day]["close"]), float(self.quotes[ticker, old]["close"])
        )
        return {
            "cutoff": day,
            "target": target,
            "symbol": ticker,
            "prior": last,
            "category": v["category"],
            "carry_growth": g,
            "carry_margin": m,
            "efficiency_change": change,
            "retail_growth": growth(float(v["units"]), float(v["prior_units"])),
            "share_change": float(v["share"]) - float(v["prior_share"]),
            "momentum": momentum,
            "retail_release": v["release"],
            "last_filing": self.filings[ticker, last]["release"],
            "retail_source": v["source"],
            "financial_source": self.filings[ticker, last]["source"],
        }

    def decide(self, target):
        old, day, _, _ = self.window(target)
        rows, inputs, excluded = [], {}, []
        for ticker in UNIVERSE:
            reason = eligible(ticker, target)
            evidence = {}
            if not reason:
                try:
                    rows.append(self.features(ticker, target, day, old, evidence))
                    inputs.update(evidence)
                except KeyError as exc:
                    reason = str(exc.args[0])
            if reason:
                excluded.append({"cutoff": day, "symbol": ticker, "reason": reason})
        if len(rows) < 3:
            raise ValueError(f"Insufficient coverage at {day}")
        score(rows)
        decision = {
            "version": VERSION,
            "cutoff": day,
            "target": target,
            "inputs": inputs,
            "rows": rows,
        }
        return decision, excluded

    def measure(self, rec):
        target = rec["target"]
        _, _, entry, end = self.window(target)

        def price(sym):
            mult = 2 if sym == "ASHOKLEY" and entry < "2025-07-16" <= end else 1
            return growth(
                float(self.quotes[sym, end]["close"]) * mult, float(self.quotes[sym, entry]["open"])
            )

        auto = price(INDEX)
        out = []
        key = digest(rec)
        for row in rec["rows"]:
            r = row.copy()
            sym = r["symbol"]
            f = self.filings[sym, target]
            if entry >= f["board"] or entry >= f["release"]:
                raise ValueError(f"Entry too late for {sym} {target}")
            g, m = self.ratios(sym, target, f["release"], {})
            ret = price(sym)
            r.update(
                actual_growth=g,
                actual_margin=m,
                entry=entry,
                exit=end,
                released=f["board"],
                filing_date=f["release"],
                return_pct=ret,
                excess_pp=ret - auto,
                auto_pct=auto,
                freeze=key,
                outcome_source=f["source"],
                entry_source=self.quotes[sym, entry]["source"],
                exit_source=self.quotes[sym, end]["source"],
            )
            for method in ("carry", "company", "cmis", "revised"):
                for field in ("growth", "margin"):
                    k = method + "_" + field
                    r[k + "_ae"] = abs(r[k] - r["actual_" + field])
            out.append(r)
        basket = mean(r["return_pct"] for r in out)
        for row in out:
            row.update(cohort_pct=basket, vs_cohort_pp=row["return_pct"] - basket)
        return out


def bounded(base, delta):
    """A weak or tiny projected change must not command a full percentile spread."""
    return min(100, max(0, base + 4 * tanh(delta / 5)))


def revised_forecast(g, m, operating, sector, margin_gap):
    gap = clip(operating - g)
    return {
        "revised_growth": g + 0.25 * gap + 0.15 * clip(sector - g),
        "revised_margin": m + 0.02 * gap - 0.15 * max(-5, min(5, margin_gap)),
    }


def score(rows):
    for r in rows:
        rivals = [x for x in rows if x is not r]
        op = clip(r["retail_growth"])
        pressure = median(clip(x["retail_growth"] - x["carry_growth"]) for x in rivals)
        g, m = r["carry_growth"], r["carry_margin"]
        r.update(
            peer_margin_gap=m - median(x["carry_margin"] for x in rivals),
            swot_gap=r["efficiency_change"] - median(x["efficiency_change"] for x in rivals),
            company_growth=g + 0.1 * op,
            company_margin=m + 0.02 * op,
            cmis_growth=g + 0.1 * op - 0.05 * pressure,
            cmis_margin=m + 0.02 * op - 0.01 * pressure,
            forecast_delta=0.1 * op - 0.05 * pressure,
        )
        # Partial pooling toward current demand and the peer centre. Bound pandemic outliers.
        sector = median(x["carry_growth"] for x in rivals)
        r.update(revised_forecast(g, m, r["retail_growth"], sector, r["peer_margin_gap"]))
    for k, field in (
        ("issuer_score", "carry_growth"),
        ("peer", "peer_margin_gap"),
        ("swot", "swot_gap"),
        ("trend", "momentum"),
        ("forecast_rank", "forecast_delta"),
    ):
        ranks = percentile({r["symbol"]: r[field] for r in rows})
        for r in rows:
            r[k] = ranks[r["symbol"]]
    for r in rows:
        fundamental = 0.40 * r["issuer_score"] + 0.25 * r["peer"]
        base = fundamental + 0.20 * r["swot"] + 0.15 * r["trend"]
        r.update(
            financials=fundamental / 0.65,
            base=base,
            legacy=0.8 * base + 0.2 * r["forecast_rank"],
            bounded=bounded(base, r["forecast_delta"]),
            revision=r["revised_growth"] - r["carry_growth"],
            revised=bounded(base, r["revised_growth"] - r["carry_growth"]),
        )


def adaptive_scores(rec, history):
    """Exploratory expanding-window IC weighting. Freeze before the current outcome join."""
    prior = [w for w in history if all(r["exit"] < rec["cutoff"] for r in w)]
    rec["training_windows"] = len(prior)
    rows = rec["rows"]
    if len(prior) < 8:
        for r in rows:
            r.update(adaptive_base=r["base"], adaptive=r["base"])
        return
    factors = ("issuer_score", "peer", "swot", "momentum", "revision")
    # Eight equivalent neutral-to-weak positive prior windows discourage extreme weights.
    strength = {}
    ranked = {}
    for k in factors:
        strength[k] = max(
            0,
            (0.05 * 8 + sum(correlation(w, k, "excess_pp") or 0 for w in prior)) / (8 + len(prior)),
        )
        ranked[k] = percentile({r["symbol"]: r[k] for r in rows})
    rec["training_through"] = prior[-1][0]["exit"]
    rec["training_decisions"] = [w[0]["freeze"] for w in prior]
    rec["weights"] = {}
    for name, keys in (("adaptive_base", factors[:-1]), ("adaptive", factors)):
        total = sum(strength[k] for k in keys)
        weights = {k: strength[k] / total if total else 1 / len(keys) for k in keys}
        rec["weights"][name] = weights
        for r in rows:
            r[name] = sum(weights[k] * ranked[k][r["symbol"]] for k in keys)


def evaluate(rows):
    windows = comparisons(rows, SIGNALS, "excess_pp", "symbol")
    errors = accuracy(rows)
    if rows:
        errors.append(
            {
                "method": "revised",
                "cases": len(rows),
                **{
                    k + "_mae_pp": mean(r["revised_" + k + "_ae"] for r in rows)
                    for k in ("growth", "margin")
                },
            }
        )
    return summarize(windows), errors, windows


def run_panel(panel=None):
    if panel is None:
        panel = Panel()
    decisions = {}
    exclusions = []
    history = []
    for i in range(23):
        rec, skipped = panel.decide(month_end("2021-03-01", 3 * i))
        adaptive_scores(rec, history)
        decisions[digest(rec)] = rec
        exclusions.extend(skipped)
        history.append(panel.measure(rec))
    rows = [r for w in history for r in w]
    summary, errors, windows = evaluate(rows)
    after, after_errors, _ = evaluate([r for w in history[8:] for r in w])
    yearly = []
    by_year = []
    for year in sorted({r["cutoff"][:4] for r in rows}):
        scores, err, _ = evaluate([r for r in rows if r["cutoff"].startswith(year)])
        yearly.extend(dict(x, year=year) for x in scores)
        by_year.extend(dict(x, year=year) for x in err)
    return {
        "cases": rows,
        "windows": windows,
        "summary": summary,
        "accuracy": errors,
        "yearly": yearly,
        "annual_errors": by_year,
        "excluded": exclusions,
        "issuers": [
            {"symbol": s, "cases": n} for s, n in Counter(r["symbol"] for r in rows).items()
        ],
        "after_warmup": after,
        "errors_after_warmup": after_errors,
        "decisions": decisions,
    }
