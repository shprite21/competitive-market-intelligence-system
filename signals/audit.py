"""Check the included evidence, and optionally the original local download cache."""

import argparse
import csv
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

from .store import AS_OF, DATA, MODELS, Ledger


def audit(cache=None):
    book = Ledger()
    facts = book.snapshot(AS_OF)
    manifest = json.loads((DATA / "sources.json").read_text(encoding="utf8"))
    for i in range(1, 13):
        month = [
            r for r in facts.values() if r["kind"] == "dispatch" and r["source"] == f"sale{i}.html"
        ]
        if {r["entity"] for r in month} != set(MODELS.values()):
            raise ValueError(f"Missing monthly dispatch observations for month {i}")
    # NSE CMTR65587. Include Budget Saturday and the Muhurat session.
    holidays = {
        "02-26",
        "03-14",
        "03-31",
        "04-10",
        "04-14",
        "04-18",
        "05-01",
        "08-15",
        "08-27",
        "10-02",
        "10-22",
        "11-05",
        "12-25",
    }
    dates = [date(2025, 1, 1) + timedelta(days=i) for i in range(365)]
    expected = [
        d.isoformat()
        for d in dates
        if (d.weekday() < 5 and d.isoformat()[5:] not in holidays) or d.isoformat() == "2025-02-01"
    ]
    sessions = (DATA / "sessions.txt").read_text().split()
    if sessions != expected:
        raise ValueError(f"Unexpected sessions {set(sessions) ^ set(expected)}")
    hashes = 0
    quotes = 0
    if cache:
        for name, meta in manifest.items():
            if "sha256" in meta:
                if hashlib.sha256((cache / name).read_bytes()).hexdigest() != meta["sha256"]:
                    raise ValueError(f"File mismatch {name}")
                hashes += 1
        for r in facts.values():
            if r["kind"] != "quote":
                continue
            with (cache / r["source"]).open(encoding="utf8") as file:
                for row in csv.reader(file, skipinitialspace=True):
                    if not row or row[0] != r["entity"]:
                        continue
                    if row[0] == "Nifty Auto":
                        a, b = 2, 5
                    elif row[1] == "EQ":
                        a, b = 4, 8
                    else:
                        continue
                    if (
                        float(row[a]) != r["values"]["open"]
                        or float(row[b]) != r["values"]["close"]
                    ):
                        raise ValueError("Price mismatch " + r["id"])
                    quotes += 1
                    break
                else:
                    raise ValueError("Missing quote " + r["id"])
    print(
        f"{len(facts)} facts, {len(manifest)} source records, {len(sessions)} sessions, "
        f"{hashes} original files rehashed and {quotes} quote pairs checked"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    audit(parser.parse_args().cache)
