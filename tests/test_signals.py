"""Point-in-time research, offline replay and dashboard integration."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from signals.forward import ingest, publish, tracking
from signals.replay import RANKS, equity_outcomes, export, run
from signals.score import equity, percentile, ratios, vehicle
from signals.store import AREA, AS_OF, DATA, MODELS, Ledger, canonical, digest, month_end, symbol

SESSIONS = (DATA / "sessions.txt").read_text().split()
ROOT = Path(__file__).resolve().parents[1]


def test_replay_portable_and_archived(tmp_path):
    book = Ledger(tmp_path / "ledger.db")
    first = run(book)
    second = run(Ledger(tmp_path / "ledger.db"))
    assert canonical(first) == canonical(second)
    assert len(list(book.archived())) == 10
    assert len(first["equities"]) == 10
    assert len(first["dispatch"]) == 24
    assert len(first["equity_windows"]) == 3 * len(RANKS)
    export(first, tmp_path)
    assert (
        json.loads((tmp_path / "decisions.json").read_text(encoding="utf8")) == first["decisions"]
    )
    for key, rec in first["decisions"].items():
        assert key == digest(rec)
        assert all(f["release"] <= rec["cutoff"] and f["verified"] for f in rec["inputs"].values())
        assert "return_pct" not in rec["rows"][0] and "future_share" not in rec["rows"][0]
        if rec["study"] == "equity":
            rows, _, _ = equity(rec["inputs"], rec["cutoff"], SESSIONS)
        else:
            rows, _ = vehicle(rec["inputs"], rec["cutoff"], rec["study"] == "dispatch")
        assert rows == rec["rows"]


def test_measured_anchors():
    result = run(Ledger())
    for row in result["equities"]:
        assert row["cutoff"] < row["entry"] < row["released"]
        assert SESSIONS.index(row["exit"]) - SESSIONS.index(row["entry"]) == 19
        assert row["exit"] < "2026"
        assert row["excess_pp"] == pytest.approx(row["return_pct"] - row["auto_pct"])
        assert row["cmis_growth"] == pytest.approx(row["carry_growth"] + row["forecast_delta"])
    maruti = next(
        r for r in result["equities"] if r["issuer"] == "MARUTI" and r["target"] == "2025-06-30"
    )
    assert maruti["actual_growth"] == pytest.approx(100 * (386052 / 357794 - 1))
    assert maruti["actual_margin"] == pytest.approx(100 * 49435 / 386052)
    assert ratios({"revenue_cr": 10, "year_ago_cr": 20, "pbt_cr": -1}) == (-50, -10)
    assert result["forecast_accuracy"][0]["growth_mae_pp"] == pytest.approx(4.126001, abs=1e-6)
    assert result["forecast_accuracy"][2]["growth_mae_pp"] == pytest.approx(4.228935, abs=1e-6)
    assert next(r for r in result["equity_summary"] if r["signal"] == "score")[
        "top_pp"
    ] == pytest.approx(1.094263, abs=1e-6)
    assert result["dispatch_summary"][1]["positive"] == 5
    assert all(r["coverage_pct"] == 40 and "service_inr" not in r for r in result["dispatch"])
    assert result["dispatch"][-1]["published"] == "2026-01-09"
    assert [r["score"] for r in result["ownership"][:2]] == [52.5, 52.5]
    assert {r["service_inr"] for r in result["ownership"]} == {8371, 10544, 13075, 20750}


def test_late_correction_duplicates_and_withdrawal():
    book = Ledger()
    day = "2025-07-15"
    before = book.snapshot(day, True)
    assert not book.snapshot(day)
    key = "dispatch/Venue/2025-06-30"
    old = before[key]
    book.add(old)
    with pytest.raises(ValueError, match="Conflicting"):
        book.add({**old, "values": {"units": 1}})
    book.add({**old, "release": "2025-07-17", "values": {"units": 2}})
    assert book.snapshot(day, True) == before
    assert book.snapshot("2025-07-17", True)[key]["values"]["units"] == 2
    assert book.snapshot("2025-07-17", True, first_release=True)[key] == old
    book.add({**old, "release": "2025-07-18", "verified": False})
    assert key not in book.snapshot("2025-07-18", True)
    assert "filing/MARUTI/2025-06-30" not in before
    assert not any(r["kind"] == "service" for r in book.snapshot("2027-04-01").values())


def test_missing_input_and_duplicate_model_are_excluded():
    facts = Ledger().snapshot("2025-07-15", True)
    del facts["quote/HYUNDAI/2025-07-15"]
    facts["catalyst/M&M/2025-06-30"]["values"]["line"] = "Scorpio"
    rows, _, issues = equity(facts, "2025-07-15", SESSIONS)
    assert {r["issuer"] for r in rows} == {"MARUTI", "TATA"}
    assert len(issues) == 2
    assert percentile({"x": 1, "y": 1}) == {"x": 50, "y": 50}


def test_issuer_boundary_and_leakage_guards():
    assert symbol("TATA", "2025-10-23") == "TATAMOTORS"
    assert symbol("TATA", "2025-10-24") == "TMPV"
    book = Ledger()
    cases = run(book)["equities"]
    assert [r["target"] for r in cases if r["issuer"] == "TATA"] == ["2025-06-30"]
    rec = next(rec for _, rec in book.archived("equity") if rec["cutoff"] == "2025-07-15")
    facts = book.snapshot(AS_OF)
    facts["filing/M&M/2025-06-30"]["release"] = "2025-07-16"
    with pytest.raises(ValueError, match="Ineligible"):
        equity_outcomes(rec, facts, SESSIONS)
    book.db.execute("UPDATE freezes SET payload='{}'")
    with pytest.raises(ValueError, match="Corrupt"):
        list(book.archived())


def counts(offsets):
    # Synthetic fixtures exercise prospective collection only. Excluded from study output.
    for offset in offsets:
        m = month_end(AS_OF, offset)
        for i, model in enumerate(MODELS.values()):
            yield json.dumps(
                {
                    "id": f"registration/{model}/{m}",
                    "kind": "registration",
                    "entity": model,
                    "period": m,
                    "release": m,
                    "effective": m,
                    "verified": True,
                    "locator": "test row",
                    "url": "https://example.org/fixture",
                    "values": {"area": AREA, "units": 100 + i * (offset + 4)},
                }
            )


def test_prospective_freeze_and_matched_service_comparison():
    book = Ledger()
    with pytest.raises(ValueError, match="RTO"):
        ingest(book, [next(counts([-1])).replace(AREA, "Other city")], AS_OF)
    ingest(book, counts([-3, -2, -1]), AS_OF)
    h = publish(book, AS_OF)
    assert publish(book, "2026-12-31") == h
    assert tracking(book, "2027-02-28")["observations"][0]["status"] == "pending"
    assert tracking(book, "2027-04-01")["observations"][0]["status"] == "missing"
    ingest(book, counts([1, 2, 3]), "2027-04-02")
    result = tracking(book, "2027-04-02")
    assert len(result["service_test"]) == 2
    assert all(r["status"] == "published" and r["freeze"] == h for r in result["observations"])
    assert sum(r["change_pp"] for r in result["observations"]) == pytest.approx(0, abs=1e-9)
    assert tracking(book, "2027-04-01")["observations"][0]["status"] == "missing"


def test_signals_workspace(monkeypatch):
    monkeypatch.setenv("APP_AUTH_REQUIRED", "false")
    monkeypatch.setenv("APP_AUTH_PASSWORD", "")
    app = AppTest.from_file(str(ROOT / "pages/3_Signals.py"), default_timeout=15).run()
    assert not app.exception
    app.selectbox[0].select("2025-07-15").run()
    app.selectbox[1].select("TATAMOTORS").run()
    app.selectbox[2].select("2025-04-30").run()
    assert not app.exception
    assert any("INE155A01022" in x.value for x in app.caption)
    assert len(app.dataframe[0].value) == 4
    assert len(app.get("download_button")) >= 7
    assert any(t.label == "Risk & costs" for t in app.tabs)
    assert any(m.value == "+1.45 pp" for m in app.metric)
    next(r for r in app.radio if r.label.startswith("Slippage")).set_value(25).run()
    assert not app.exception
    assert any(m.value == "+1.08 pp" for m in app.metric)


def test_direct_signals_link_obeys_auth(monkeypatch):
    monkeypatch.setenv("APP_AUTH_REQUIRED", "true")
    monkeypatch.setenv("APP_AUTH_PASSWORD", "")
    app = AppTest.from_file(str(ROOT / "pages/3_Signals.py"), default_timeout=15).run()
    assert not app.exception and not app.dataframe
    assert "locked" in app.error[0].value


def test_verified_claim_dedup_and_peer_coverage():
    book = Ledger()
    day = "2025-07-15"
    without = equity(book.snapshot(day, True), day, SESSIONS)[0]

    def claim(issuer, period):
        return {
            "kind": "claim",
            "id": f"claim/{issuer}/{period}",
            "period": period,
            "entity": issuer,
            "release": period,
            "observed": period,
            "effective": period,
            "verified": True,
            "url": "https://example.org/news",
            "locator": "paragraph two",
            "values": {
                "type": "Threat",
                "fact_id": "event/shared",
                "claim": "Test claim",
                "excerpt": "Checked text",
                "exposure": "Exposure to event",
            },
        }

    incomplete = claim("M&M", "2025-05-01")
    incomplete["values"]["excerpt"] = ""
    with pytest.raises(ValueError, match="excerpt"):
        book.add(incomplete)
    book.add(claim("M&M", "2025-05-02"))
    partial = equity(book.snapshot(day, True), day, SESSIONS)[0]
    assert [r["score"] for r in partial] == [r["score"] for r in without]
    for entity in MODELS:
        book.add(claim(entity, "2025-05-03"))
    scored = equity(book.snapshot(day, True), day, SESSIONS)[0]
    assert all(r["reviewed_events"] == ["event/shared"] for r in scored)
    for row in scored:
        original = next(x for x in without if x["issuer"] == row["issuer"])
        assert row["swot"] == original["swot"] / 2
