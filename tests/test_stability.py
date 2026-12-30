"""Order-level reconciliation, calendar regression and portfolio timing."""

import csv
from collections import defaultdict
from statistics import mean

import pytest

from signals.execution import charges, execute
from signals.panel import INDEX, SIGNALS, Panel, run_panel
from signals.stability import (
    BUDGET,
    EXTRA,
    SCENARIOS,
    SPECIAL,
    allocations,
    export,
    sector_prices,
    selections,
    stability,
    state,
)


@pytest.fixture(scope="module")
def replay():
    return stability()


@pytest.mark.parametrize(
    ("date", "exchange", "ipft"),
    [
        ("2022-03-31", 345, 0.01),
        ("2023-04-01", 325, 10),
        ("2024-04-01", 322, 10),
        ("2024-10-01", 297, 10),
        ("2026-03-01", 307, 0.01),
    ],
)
def test_fee_schedule(date, exchange, ipft):
    buy = charges(date, 10_000_000, False)
    sell = charges(date, 10_000_000, True)
    assert buy["exchange"] == exchange
    assert sell["ipft"] == ipft
    assert buy["stamp"] == pytest.approx(1500)
    assert sell["stamp"] == buy["dp"] == 0
    assert sell["dp"] == 15.34
    assert sell["gst"] == pytest.approx(0.18 * (exchange + ipft + 10))
    assert sell["stt"] == buy["stt"] == 10_000


def test_bonus_and_idle_cash():
    panel = Panel()
    entry, end = "2025-07-14", "2025-08-08"
    trade = execute(panel, "ASHOKLEY", entry, end, 100_000, 0)
    assert trade["sold"] == 2 * trade["qty"] > 0
    assert trade["slippage"] == pytest.approx(0)
    empty = execute(panel, "ASHOKLEY", entry, end, 1, 5)
    assert empty["net"] == empty["fees"] == empty["qty"] == 0
    assert empty["idle"] == 1
    with pytest.raises(ValueError):
        execute(panel, "ASHOKLEY", entry, end, 100_000, -1)


def test_cutoff_history_isolation():
    panel = Panel()
    prices = sector_prices(panel)
    assert set(SPECIAL) <= set(panel.days) and "2026-01-15" not in panel.days
    # The execution tape contains index opens and closes on trade dates only.
    index = {
        day: float(row["close"]) for (symbol, day), row in panel.quotes.items() if symbol == INDEX
    }
    assert len(index) == 50
    for day, close in index.items():
        assert prices[panel.days.index(day)] == pytest.approx(close, abs=0.01)
    for rec in run_panel(panel)["decisions"].values():
        day = rec["cutoff"]
        idx = panel.days.index(day)
        env = state(panel, prices, day)
        assert state(panel, prices[: idx + 1], day) == env
        assert env["history_from"] == panel.days[idx - 252]
        assert env["regime"] == (
            "stress" if env["trend_pct"] < 0 or env["vol20"] > env["vol252"] else "normal"
        )
        picks, _ = selections(rec["rows"], env["regime"])
        assert picks["regime"] == picks["three" if env["regime"] == "stress" else "two"]
        assert list(allocations("tilted", picks).values()) == [50000, 25000, 25000]


def test_ties_share_both_budgets():
    rows = [
        {"symbol": name, **dict.fromkeys(SIGNALS, score)}
        for name, score in zip("ABCD", [6, 6, 4, 4], strict=True)
    ]
    picks, gap = selections(rows, "normal")
    assert gap == 0
    assert picks["adaptive"] == picks["close_call"] == ("A", "B")
    assert list(allocations("tilted", picks).values()) == [31250, 31250, 18750, 18750]


def test_reconcile_all_trades(replay):
    grouped = defaultdict(list)

    def key(r):
        return r["cutoff"], r["signal"], r["bps"]

    for t in replay["orders"]:
        assert t["idle"] >= -1e-8
        assert t["cutoff"] < t["entry"] < t["exit"]
        assert t["net"] == pytest.approx(t["gross"] - t["fees"] - t["slippage"])
        assert t["net"] == pytest.approx(t["sold"] * t["sell"] - t["qty"] * t["buy"] - t["fees"])
        grouped[key(t)].append(t)
    assert (
        len(grouped) == len(replay["windows"]) == 23 * len(SCENARIOS) * (len(SIGNALS) + len(EXTRA))
    )
    for w in replay["windows"]:
        trades = grouped[key(w)]
        assert sum(t["budget"] for t in trades) == pytest.approx(BUDGET)
        assert w["net_pct"] == pytest.approx(100 * sum(t["net"] for t in trades) / BUDGET)
        assert w["net_pp"] == pytest.approx(w["whole_pct"] - w["drag_pp"] - w["auto_pct"])
        if w["signal"] == "equal":
            assert w["basket_pp"] == 0


def test_calendar_attribution_and_costed_results(replay):
    audit = replay["audit"]
    assert [(r["old_exit"], r["exit"]) for r in audit if r["old_exit"] != r["exit"]] == [
        ("2024-02-12", "2024-02-09"),
        ("2026-11-11", "2026-11-09"),
    ]
    assert [(r["old_pick"], r["pick"]) for r in audit if r["pick"] != r["old_pick"]] == [
        ("EICHERMOT", "FORCEMOT")
    ]
    assert mean(x["old_pp"] for x in audit[-4:]) == pytest.approx(-0.96197373)
    assert mean(x["corrected_pp"] for x in audit[-4:]) == pytest.approx(3.25651573)
    rows = {x["signal"]: x for x in replay["summary"] if x["period"] == "active" and x["bps"] == 5}
    assert rows["adaptive"]["windows"] == 15
    assert rows["adaptive"]["net_pp"] == pytest.approx(2.93155999)
    assert rows["tilted"]["net_pp"] == pytest.approx(1.45087092)
    assert rows["tilted"]["dispersion_pp"] < rows["adaptive"]["dispersion_pp"]
    assert rows["tilted"]["worst_pp"] > rows["adaptive"]["worst_pp"]


def test_report_files(tmp_path, replay):
    export(replay, tmp_path)
    for name in replay:
        with (tmp_path / f"{name}.csv").open(encoding="utf8") as f:
            assert len(list(csv.DictReader(f))) == len(replay[name])
    assert "2026 excluding January" in (tmp_path / "results.md").read_text(encoding="utf8")
