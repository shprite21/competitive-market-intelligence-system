"""CMIS conditional ranking v1. Fit on completed quarterly windows only."""

from statistics import mean

from .score import correlation, percentile

FACTORS = ("issuer_score", "peer", "swot", "momentum", "revision")
VERSION = "conditional-1"
HALF_LIFE = 4
CAP = 0.40


def conditional_weights(history, environment, cutoff):
    # Each item holds only the market state at the training decision and its realised cross-section.
    past = [(env, rows) for env, rows in history if rows and all(r["exit"] < cutoff for r in rows)]
    if len(past) < 8:
        raise ValueError("Eight completed windows required")
    if any(a[1][0]["exit"] >= b[1][0]["exit"] for a, b in zip(past, past[1:], strict=False)):
        raise ValueError("Training windows must be chronological")
    mass = []
    for age, (env, _) in enumerate(reversed(past)):
        similarity = sum(env[k] == environment[k] for k in ("direction", "volatility"))
        mass.append(2 ** (similarity - age / HALF_LIFE))
    mass.reverse()
    stats = {}
    for key in FACTORS:
        ic = [correlation(rows, key, "excess_pp") or 0.0 for _, rows in past]
        local = sum(x * w for x, w in zip(ic, mass, strict=True)) / sum(mass)
        # Blend a long-run anchor with conditional evidence. Preserve some weight for weak factors.
        strength = 0.02 + max(0.0, (mean(ic) + local) / 2)
        stats[key] = {"global_ic": mean(ic), "conditional_ic": local, "strength": strength}
    remaining = list(FACTORS)
    weights = {}
    while remaining:
        budget = 1 - sum(weights.values())
        total = sum(stats[k]["strength"] for k in remaining)
        trial = {k: budget * stats[k]["strength"] / total for k in remaining}
        largest = max(trial, key=trial.get)
        if trial[largest] <= CAP:
            weights.update(trial)
            break
        weights[largest] = CAP
        remaining.remove(largest)
    return weights, stats


def rank(rows, weights):
    ranks = {k: percentile({r["symbol"]: r[k] for r in rows}) for k in FACTORS}
    return {r["symbol"]: sum(weights[k] * ranks[k][r["symbol"]] for k in FACTORS) for r in rows}
