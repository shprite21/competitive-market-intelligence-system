import pytest

from signals.challenge import Panel, challenge, freeze, load_tape, run_panel
from signals.store import digest


def test_holdout_isolation():
    panel = Panel()
    data = run_panel(panel)
    load_tape(panel)
    before = freeze(panel, data)
    assert len(before) == 30
    for key, rec in before.items():
        assert key == digest(rec)
        assert rec["training_through"] < rec["cutoff"]
        assert set(rec["training_decisions"]) <= data["decisions"].keys()
        weights = rec["weights"]["conditional"]
        assert sum(weights.values()) == pytest.approx(1)
        assert max(weights.values()) <= 0.4
        if rec["sample"] == "holdout":
            i = panel.days.index(rec["cutoff"])
            for row in rec["rows"]:
                panel.quotes[row["symbol"], panel.days[i + 20]]["close"] = "1"
    assert freeze(panel, data) == before


def test_paired_results():
    out = challenge()
    rows = [r for r in out["summary"] if r["group"] == "all" and r["bps"] == 5]
    assert len(out["orders"]) == 300
    assert [r["net_pp"] for r in rows] == pytest.approx([2.932, 0.439, -2.413, -0.301], abs=0.001)
    assert rows[-1]["switched"] == 7
    assert rows[-1]["better"] == 5
    windows = sorted((r for r in out["windows"] if r["bps"] == 5), key=lambda r: r["entry"])
    assert all(a["exit"] < b["entry"] for a, b in zip(windows, windows[1:], strict=False))
