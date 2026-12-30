"""Append-only evidence vintages and content-addressed decisions."""

import hashlib
import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).parent / "data"
VERSION = "cmis-pv-1.0"
AS_OF = "2026-12-26"
MODELS = {"MARUTI": "Brezza", "HYUNDAI": "Venue", "M&M": "XUV 3XO", "TATA": "Nexon"}
ISINS = {
    "MARUTI": "INE585B01010",
    "HYUNDAI": "INE0V6F01027",
    "M&M": "INE101A01026",
    "TATA": "INE155A01022",
}
AREA = "Bengaluru KA01,KA02,KA03,KA04,KA05"
TERMS = ("price", "service", "workshops", "warranty", "availability")
CLAIMS = {"Strength": 100, "Weakness": 0, "Opportunity": 100, "Threat": 0, "Neutral": 50}


def symbol(entity, day):
    if entity == "TATA":
        return "TMPV" if day >= "2025-10-24" else "TATAMOTORS"
    return entity


def month_end(day, offset=0):
    d = date.fromisoformat(day)
    year, month = divmod(d.year * 12 + d.month + offset, 12)
    return (date(year, month + 1, 1) - timedelta(days=1)).isoformat()


def canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class Ledger:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS facts(
            id TEXT, release TEXT, observed TEXT, payload TEXT NOT NULL,
            PRIMARY KEY(id, release, observed));
        CREATE TABLE IF NOT EXISTS freezes(
            hash TEXT PRIMARY KEY, cutoff TEXT, study TEXT, payload TEXT NOT NULL);
        """)
        sources = json.loads((DATA / "sources.json").read_text(encoding="utf8"))
        with self.db:
            for line in (DATA / "evidence.jsonl").read_text(encoding="utf8").splitlines():
                row = json.loads(line)
                self.add({**row, **sources[row["source"]]})

    def add(self, row):
        key = "/".join(row[x] for x in ("kind", "entity", "period"))
        if row["id"] != key or not row["locator"].strip() or not row["url"].startswith("https://"):
            raise ValueError("Invalid fact key or source")
        for k in ("period", "release", "observed", "effective"):
            if date.fromisoformat(row[k]).isoformat() != row[k]:
                raise ValueError("Use ISO dates")
        if row["release"] < row["period"] or row["observed"] < row["release"]:
            raise ValueError("Invalid release chronology")
        if row["kind"] == "claim":
            v = row["values"]
            if (
                row["entity"] not in MODELS
                or v.get("type") not in CLAIMS
                or not all(
                    v.get(key, "").strip() for key in ("fact_id", "excerpt", "claim", "exposure")
                )
                or not v["fact_id"].startswith("event/")
                or not v["fact_id"][6:].strip()
            ):
                raise ValueError(
                    "Provide a checked excerpt, independent event ID, exposure and typed claim"
                )
        if row["kind"] == "registration":
            v = row["values"]
            if (
                row["entity"] not in MODELS.values()
                or row["period"] != month_end(row["period"])
                or v.get("area") != AREA
                or type(v.get("units")) is not int
                or v["units"] < 0
            ):
                raise ValueError(
                    "Expected a monthly first-registration count in the fixed RTO cohort"
                )
        payload = canonical(row)
        args = (key, row["release"], row["observed"])
        old = self.db.execute(
            "SELECT payload FROM facts WHERE id=? AND release=? AND observed=?", args
        ).fetchone()
        if old and old[0] != payload:
            raise ValueError("Conflicting vintage for " + key)
        self.db.execute("INSERT OR IGNORE INTO facts VALUES(?,?,?,?)", (*args, payload))

    def snapshot(self, day, historical=False, first_release=False):
        # Replays use original public releases. Prospective decisions also require local receipt.
        date.fromisoformat(day)
        found = {}
        for (payload,) in self.db.execute(
            "SELECT payload FROM facts WHERE release<=? ORDER BY release,observed,id", (day,)
        ):
            r = json.loads(payload)
            if r["effective"] > day or (not historical and r["observed"] > day):
                continue
            if first_release and r["id"] in found:
                continue
            if (
                r["kind"] in TERMS
                and (date.fromisoformat(day) - date.fromisoformat(r["period"])).days > 90
            ):
                continue
            if r["verified"] is True:
                found[r["id"]] = r
            else:
                found.pop(r["id"], None)
        return found

    def freeze(self, study, cutoff, rows, inputs):
        if any(
            max(r["release"], r["effective"]) > cutoff or r["verified"] is not True
            for r in inputs.values()
        ):
            raise ValueError("Cannot archive future or unverified evidence")
        record = {
            "study": study,
            "cutoff": cutoff,
            "version": VERSION,
            "rows": rows,
            "inputs": inputs,
        }
        h = digest(record)
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO freezes VALUES (?,?,?,?)",
                (h, cutoff, study, canonical(record)),
            )
        return h

    def archived(self, study=None):
        for h, payload in self.db.execute("SELECT hash,payload FROM freezes ORDER BY cutoff,hash"):
            record = json.loads(payload)
            if digest(record) != h:
                raise ValueError("Corrupt decision archive")
            if study is None or record["study"] == study:
                yield h, record
