"""Multi-year evidence, isolation, walk-forward and matched comparisons."""

import json
from copy import deepcopy

import pytest

from signals.panel import SIGNALS, Panel, adaptive_scores, bounded, eligible
from signals.store import digest
from signals.study import export, study


@pytest.fixture(scope="module")
def result():
    return study()


def test_coverage_and_archive(result, tmp_path):
    export(result, tmp_path)
    archive = json.loads((tmp_path / "decisions.json").read_text(encoding="utf8"))
    assert archive == result["decisions"]
    assert len(archive) == 23
    assert len(result["issuers"]) == 11
    assert len(result["cases"]) == 175
    assert len(result["cases"]) + len(result["excluded"]) == 23 * 11
    assert len(result["windows"]) == len(SIGNALS) * 23
    for key, rec in archive.items():
        assert digest(rec) == key
        for r in rec["inputs"].values():
            assert r.get("release", r.get("day")) <= rec["cutoff"]
        assert all("actual_growth" not in row and "return_pct" not in row for row in rec["rows"])
        if "weights" in rec:
            assert rec["training_through"] < rec["cutoff"]
            assert all(archive[h]["cutoff"] < rec["cutoff"] for h in rec["training_decisions"])
            for weights in rec["weights"].values():
                assert sum(weights.values()) == pytest.approx(1)


def test_dates_prices_and_bonus(result):
    panel = Panel()
    for row in result["cases"]:
        assert row["retail_release"] < row["cutoff"] < row["entry"] < row["released"]
        assert panel.days.index(row["exit"]) - panel.days.index(row["entry"]) == 19
        assert row["excess_pp"] == pytest.approx(row["return_pct"] - row["auto_pct"])
    bonus = next(
        r for r in result["cases"] if r["symbol"] == "ASHOKLEY" and r["cutoff"] == "2025-07-11"
    )
    assert bonus["return_pct"] == pytest.approx(-7.664)
    assert eligible("TATAMOTORS", "2025-09-30")
    assert eligible("BAJAJ-AUTO", "2026-03-31")


def test_point_in_time_inputs_and_early_announcement():
    panel = Panel()
    t = "2025-06-30"
    rec, _ = panel.decide(t)
    panel.filings["MARUTI", t]["revenue"] = "1"
    panel.quotes["MARUTI", "2025-08-08"]["close"] = "1"
    assert panel.decide(t)[0] == rec
    panel.filings["MARUTI", t]["board"] = "2025-07-14"
    with pytest.raises(ValueError, match="Entry too late"):
        panel.measure(rec)
    panel.retail["MARUTI", t]["release"] = "2025-07-12"
    assert "MARUTI" not in {r["symbol"] for r in panel.decide(t)[0]["rows"]}


def test_lagged_learning_has_no_access_to_unmatured_windows(result):
    archive = list(result["decisions"].values())
    rec = deepcopy(archive[9])
    windows = [[row for row in result["cases"] if row["cutoff"] == x["cutoff"]] for x in archive]
    adaptive_scores(rec, windows)
    assert rec == archive[9]
    assert all("weights" not in x for x in archive[:8])
    assert all(x["training_windows"] >= 8 for x in archive[8:])


def test_signed_statement_reconciliation_and_forecast_cap():
    panel = Panel()
    g, m = panel.ratios("M&M", "2025-06-30", "2025-08-10", {})
    assert g == pytest.approx(100 * (45435.88 / 37010.06 - 1))
    assert m == pytest.approx(100 * 5644.11 / 45435.88)
    assert bounded(50, 0) == 50
    assert bounded(50, 1000) <= 54
    assert bounded(50, -1000) >= 46
    assert 0 <= bounded(1, -99) <= bounded(99, 99) <= 100


def test_reported_metrics_and_pick_switches(result):
    measures = {r["signal"]: r for r in result["after_warmup"]}
    assert measures["adaptive"]["top_pp"] == pytest.approx(3.640359136)
    assert measures["adaptive"]["cases"] == 118
    assert result["accuracy"][-1]["growth_mae_pp"] < result["accuracy"][0]["growth_mae_pp"]
    assert sum(r["changed"] for r in result["switches"] if r["variant"] == "legacy") == 6
    assert [
        r["cutoff"] for r in result["switches"] if r["variant"] == "adaptive" and r["changed"]
    ] == ["2026-01-12"]
    assert [x["leaders"] for x in result["pilot_windows"] if x["signal"] == "bounded"] == [
        "M&M"
    ] * 3
