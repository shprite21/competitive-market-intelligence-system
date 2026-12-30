"""Rule definitions. Pure scoring functions receive only a publication-time snapshot."""

from statistics import mean, median

from .store import AREA, CLAIMS, ISINS, MODELS, TERMS, month_end, symbol

GROUPS = {"issuer_score": 0.40, "peer": 0.25, "swot": 0.20, "intelligence": 0.15}
WEIGHTS = {
    "adoption": 0.40,
    "price": 0.20,
    "service": 0.15,
    "warranty": 0.075,
    "workshops": 0.075,
    "availability": 0.10,
}
CYCLES = {"2025-04-15": "2025-03-31", "2025-07-15": "2025-06-30", "2025-10-27": "2025-09-30"}


def percentile(values):
    """Midrank, ties share points. A uniform cohort has no directional signal."""
    if len(values) < 2:
        return dict.fromkeys(values, 50.0)
    return {
        k: 100
        * (sum(x < v for x in values.values()) + 0.5 * (sum(x == v for x in values.values()) - 1))
        / (len(values) - 1)
        for k, v in values.items()
    }


def correlation(rows, key, outcome):
    def ranks(field):
        return list(percentile({i: r[field] for i, r in enumerate(rows)}).values())

    x, y = ranks(key), ranks(outcome)
    norm = (sum((a - 50) ** 2 for a in x) * sum((b - 50) ** 2 for b in y)) ** 0.5
    return sum((a - 50) * (b - 50) for a, b in zip(x, y, strict=True)) / norm if norm else None


def growth(x, y):
    return 100 * (x / y - 1)


def ratios(v):
    return growth(v["revenue_cr"], v["year_ago_cr"]), 100 * v["pbt_cr"] / v["revenue_cr"]


class Evidence:
    def __init__(self, facts):
        self.facts = facts
        self.used = {}

    def get(self, kind, entity, period):
        key = f"{kind}/{entity}/{period}"
        row = self.facts[key]
        self.used[key] = row
        return row["values"]

    def shares(self, kind, months):
        counts = {
            model: sum(self.get(kind, model, m)["units"] for m in months)
            for model in MODELS.values()
        }
        total = sum(counts.values())
        if not total:
            raise ValueError("No observed units")
        return {k: 100 * v / total for k, v in counts.items()}


def share_signal(ev, kind, cutoff):
    # One full reporting month of lag. Require the same twelve cells for all comparisons.
    months = [month_end(cutoff, i) for i in (-3, -2, -1)]
    prior = ev.shares(kind, months)
    early = ev.shares(kind, months[:2])
    latest = ev.shares(kind, months[-1:])
    change = {m: latest[m] - early[m] for m in prior}
    return prior, change, percentile(change)


def vehicle(facts, cutoff, proxy=False):
    ev = Evidence(facts)
    models = list(MODELS.values())
    rows = {
        m: {"cutoff": cutoff, "model": m, "area": "India wholesale" if proxy else AREA}
        for m in models
    }
    components = {}
    try:
        prior, delta, components["adoption"] = share_signal(
            ev, "dispatch" if proxy else "registration", cutoff
        )
        for model, r in rows.items():
            r.update(trailing_share=prior[model], trend_pp=delta[model])
    except (KeyError, ValueError):
        if proxy:
            raise
    if not proxy:
        for kind in TERMS:
            raw = {}
            for model, r in rows.items():
                matches = [f for f in facts.values() if f["kind"] == kind and f["entity"] == model]
                if not matches:
                    continue
                item = max(matches, key=lambda f: f["period"])
                v = ev.get(kind, model, item["period"])
                if kind == "price":
                    raw[model] = -v["inr"]
                    r.update(trim=v["trim"], price_inr=v["inr"])
                elif kind == "service":
                    cost = v["parts_inr"] + v["labour_inr"]
                    if cost != sum(v["visits_inr"]):
                        raise ValueError("Service schedule does not reconcile")
                    r.update(
                        service_inr=cost,
                        parts_inr=v["parts_inr"],
                        labour_inr=v["labour_inr"],
                        tax=v["tax"],
                        consumables=v["consumables"],
                    )
                    raw[model] = -cost
                elif kind == "workshops":
                    raw[model] = r["listings"] = v["count"]
                elif kind == "warranty":
                    raw[model] = min(
                        v["years"] / 3, 1 if v["km"] == "Unlimited" else v["km"] / 30000, 1
                    )
                    r.update(years=v["years"], km=str(v["km"]), terms=v["terms"])
                else:
                    raw[model] = r["available"] = v["available"]
            if len(raw) == len(models):
                components[kind] = percentile(raw)
    if not components:
        raise ValueError("No comparable inputs across the four models")
    coverage = sum(WEIGHTS[k] for k in components)
    for model, r in rows.items():
        pts = {k: WEIGHTS[k] * s[model] for k, s in components.items()}
        r.update({k + "_points": v for k, v in pts.items()})
        r.update(
            score=sum(pts.values()) / coverage,
            coverage_pct=100 * coverage,
            absent=", ".join(k for k in WEIGHTS if k not in pts),
        )
        reduced = [k for k in pts if k not in ("service", "warranty", "workshops")]
        if reduced:
            r["without_service"] = sum(pts[k] for k in reduced) / sum(WEIGHTS[k] for k in reduced)
    return sorted(rows.values(), key=lambda r: -r["score"]), ev.used


def clip(x):
    return max(-25, min(25, x))


def forecast(row, peers):
    # Shrink a single adjacent nameplate's unit surprise. Peer pressure offsets own growth.
    own = clip(row["operating_yoy"])
    pressure = median(clip(p["operating_yoy"] - p["carry_growth"]) for p in peers)
    row.update(
        peer_pressure=pressure,
        company_growth=row["carry_growth"] + 0.10 * own,
        company_margin=row["carry_margin"] + 0.02 * own,
        peer_margin_gap=row["carry_margin"] - median(p["carry_margin"] for p in peers),
    )
    row.update(
        cmis_growth=row["company_growth"] - 0.05 * pressure,
        cmis_margin=row["company_margin"] - 0.01 * pressure,
        forecast_delta=0.10 * own - 0.05 * pressure,
    )


def reviewed_swot(ev, rows, target):
    """Use independent reviewed events only with full, matched peer coverage."""
    # Underlying dispatches and financials already drive the quantitative groups.
    existing = {f["url"].split("#")[0] for f in ev.used.values()}
    for r in rows:
        selected = {}
        for f in ev.facts.values():
            if (
                f["kind"] != "claim"
                or f["entity"] != r["issuer"]
                or not r["prior"] < f["period"] <= target
                or f["url"].split("#")[0] in existing
            ):
                continue
            v = f["values"]
            other = selected.get(v["fact_id"])
            if other and other["values"]["type"] != v["type"]:
                raise ValueError("Contradictory directions for one reviewed event")
            selected.setdefault(v["fact_id"], f)
        r["reviewed_events"] = list(selected)
        if selected:
            for source in selected.values():
                ev.used[source["id"]] = source
            r["reviewed_swot"] = mean(CLAIMS[f["values"]["type"]] for f in selected.values())
    if all("reviewed_swot" in r for r in rows):
        for r in rows:
            r["swot"] = (r["swot"] + r["reviewed_swot"]) / 2


def equity(facts, cutoff, sessions, target=None):
    ev = Evidence(facts)
    target = target or CYCLES[cutoff]
    if (
        target >= cutoff
        or month_end(target) != target
        or target[5:7] not in {"03", "06", "09", "12"}
    ):
        raise ValueError("Expected a completed calendar quarter")
    if sessions.index(cutoff) < 20 or sessions != sorted(set(sessions)):
        raise ValueError("Need at least 21 ordered trading sessions")
    prior = month_end(target, -3)
    past = sessions[sessions.index(cutoff) - 20]
    rows = []
    missing = []
    for issuer, model in MODELS.items():
        if issuer == "TATA" and target in ("2025-03-31", "2025-09-30", "2025-12-31"):
            missing.append(
                "Tata excluded for "
                + ("discontinued operations" if target == "2025-03-31" else "demerger")
            )
            continue
        ticker = symbol(issuer, cutoff)
        if f"filing/{issuer}/{target}" in facts:
            missing.append(f"{issuer} has already reported")
            continue
        try:
            f = ev.get("filing", issuer, prior)
            if issuer == "TATA" and target > "2025-12-31" and f["scope"] != "TMPV continuing":
                raise KeyError("Incompatible TMPV scope")
            operating = ev.get("operating", issuer, target)
            event = ev.get("catalyst", issuer, target)
            close = ev.get("quote", ticker, cutoff)["close"]
            old = ev.get("quote", ticker, past)["close"]
            start = ev.get("dispatch", model, month_end(target, -2))["units"]
            end = ev.get("dispatch", model, target)["units"]
            if len({model.casefold(), operating["line"].casefold(), event["line"].casefold()}) != 3:
                raise KeyError("Duplicate model evidence")
        except KeyError as exc:
            missing.append(f"{issuer} unavailable • {exc.args[0]}")
            continue
        g, m = ratios(f)
        op = growth(operating["units"], operating["prior_units"])
        catalyst = growth(event["units"], event["prior_units"])
        rows.append(
            {
                "issuer": issuer,
                "symbol": ticker,
                "isin": ISINS[issuer],
                "model": model,
                "cutoff": cutoff,
                "target": target,
                "prior": prior,
                "scope": f["scope"],
                "carry_growth": g,
                "carry_margin": m,
                "operating_line": operating["line"],
                "operating_yoy": op,
                "event_line": event["line"],
                "catalyst_yoy": catalyst,
                "momentum": growth(close, old),
                "start_units": start,
                "end_units": end,
                "model_change": growth(end, start),
            }
        )
    if len(rows) < 2:
        return [], ev.used, missing
    for r in rows:
        peers = [p for p in rows if p is not r]
        forecast(r, peers)
        r["peers"] = ", ".join(p["symbol"] for p in peers)
        rival_change = median(p["model_change"] for p in peers)
        gap = r["model_change"] - rival_change
        r["swot_gap"] = gap
        claim = (
            "Strength"
            if r["model_change"] > 0
            else "Weakness"
            if r["model_change"] < 0
            else "Neutral"
        )
        external = (
            "Threat" if rival_change > 0 else "Opportunity" if rival_change < 0 else "Neutral"
        )
        r["swot_claim"] = (
            f"{claim} · {r['model']} moved from {r['start_units']:,} to {r['end_units']:,} dispatches. "
            f"{external} · Median peer dispatches moved {rival_change:+.1f}%. "
            f"The first-to-last month growth gap was {gap:+.1f} pp."
        )
        r["competitive_event"] = (
            f"{r['event_line']} dispatches {r['catalyst_yoy']:+.1f}% YoY in the final month."
        )
    for component, field in (
        ("issuer_score", "carry_growth"),
        ("peer", "peer_margin_gap"),
        ("swot", "swot_gap"),
        ("catalyst", "catalyst_yoy"),
        ("price_trend", "momentum"),
        ("forecast", "forecast_delta"),
    ):
        scores = percentile({r["issuer"]: r[field] for r in rows})
        for r in rows:
            r[component] = scores[r["issuer"]]
    reviewed_swot(ev, rows, target)
    for r in rows:
        # Distinct model lines support SWOT, operating surprise and catalyst. Only incremental
        # forecast information enters the overlay, keeping the prior filing in the base once.
        r["intelligence"] = (r["catalyst"] + r["price_trend"]) / 2
        points = {k: r[k] * w for k, w in GROUPS.items()}
        r.update({k + "_points": v for k, v in points.items()})
        r["financials"] = (points["issuer_score"] + points["peer"]) / 0.65
        r["financials_swot"] = (points["issuer_score"] + points["peer"] + points["swot"]) / 0.85
        r["base"] = sum(points.values())
        r["equal_weights"] = mean(r[k] for k in GROUPS)
        r["score"] = 0.8 * r["base"] + 0.2 * r["forecast"]
        r["coverage_pct"] = 100
    return sorted(rows, key=lambda r: -r["score"]), ev.used, missing
