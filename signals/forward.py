"""Local prospective register. Imports are intentionally separate from historical results."""

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

from .panel import bounded, revised_forecast
from .replay import comparisons, product_outcomes, summarize
from .score import equity, vehicle
from .store import AS_OF, MODELS, TERMS, Ledger, canonical

PATH = Path(__file__).resolve().parents[1] / ".cmis" / "forward.sqlite"
IST = timezone(timedelta(hours=5, minutes=30))


def today():
    return datetime.now(IST).date().isoformat()


def ingest(book, lines, received):
    with book.db:
        for line in lines:
            row = json.loads(line)
            kind = row["kind"]
            if kind not in (
                *TERMS,
                "registration",
                "quote",
                "filing",
                "dispatch",
                "operating",
                "catalyst",
                "claim",
            ):
                raise ValueError("Unsupported input")
            if row.get("verified") is not True:
                raise ValueError("Review each source before import")
            row["observed"] = received
            if kind in TERMS and row["entity"] not in MODELS.values():
                raise ValueError("Unknown trim group")
            if kind == "availability" and type(row["values"]["available"]) is not bool:
                raise ValueError("Provide true or false dealer availability")
            if kind == "service":
                v = row["values"]
                if v["parts_inr"] + v["labour_inr"] != sum(v["visits_inr"]):
                    raise ValueError("Service totals disagree")
            book.add(row)


def publish(book, day, target=None, sessions=None):
    study = "forecast" if target else "registration"
    for h, record in book.archived(study):
        if record["cutoff"][:7] == day[:7]:
            return h
    facts = book.snapshot(day)
    if target:
        rows, used, missing = equity(facts, day, sessions, target)
        if not rows:
            raise ValueError("No eligible issuer cohort. " + " / ".join(missing))
        for row in rows:
            peer_growth = median(r["carry_growth"] for r in rows if r is not row)
            row.update(
                revised_forecast(
                    row["carry_growth"],
                    row["carry_margin"],
                    row["operating_yoy"],
                    peer_growth,
                    row["peer_margin_gap"],
                )
            )
            row.update(
                legacy=row["score"],
                bounded=bounded(row["base"], row["forecast_delta"]),
                score=row["base"],
                ranking_rule="base with forecasts shown separately",
            )
        rows.sort(key=lambda row: -row["score"])
    else:
        rows, used = vehicle(facts, day)
    return book.freeze(study, day, rows, used)


def tracking(book, day):
    facts = book.snapshot(day)
    rows = []
    for h, record in book.archived("registration"):
        if record["cutoff"] <= day:
            for row in product_outcomes(record, facts, day):
                rows.append(dict(row, freeze=h))
    matched = [
        r for r in rows if "service_points" in r and "change_pp" in r and "without_service" in r
    ]
    return {
        "observations": rows,
        "rankings": summarize(comparisons(rows, ("score", "trailing_share"), "change_pp", "model")),
        "service_test": summarize(
            comparisons(matched, ("score", "without_service"), "change_pp", "model")
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=PATH)
    parser.add_argument("--import-file", type=Path)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--quarter", help="For issuer forecasts supply the quarter end YYYY-MM-DD")
    parser.add_argument("--sessions", type=Path, help="One ISO trading day per line through today")
    opts = parser.parse_args()
    opts.db.parent.mkdir(parents=True, exist_ok=True)
    book = Ledger(opts.db)
    day = today()
    if opts.import_file:
        ingest(book, opts.import_file.read_text(encoding="utf8").splitlines(), day)
    if opts.publish:
        if opts.quarter and not opts.sessions:
            parser.error("Issuer forecasts need --sessions")
        sessions = opts.sessions.read_text().split() if opts.sessions else None
        publish(book, day, opts.quarter, sessions)
    print(
        canonical(
            dict(
                as_of=day,
                seed=AS_OF,
                **tracking(book, day),
                forecasts=dict(book.archived("forecast")),
            )
        )
    )


if __name__ == "__main__":
    main()
