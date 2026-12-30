"""Delivery accounting for one independently funded, round-trip research window."""

from math import floor


def charges(day, value, selling):
    # Rupees per crore. DP is a flat all-in scenario per stock sold.
    if day >= "2026-03-01":
        exchange, ipft = 307, 0.01
    elif day >= "2024-10-01":
        exchange, ipft = 297, 10
    elif day >= "2024-04-01":
        exchange, ipft = 322, 10
    elif day >= "2023-04-01":
        exchange, ipft = 325, 10
    else:
        exchange, ipft = 345, 0.01
    crore = value / 10_000_000
    return {
        "stt": value * 0.001,
        "stamp": 0 if selling else value * 0.00015,
        "exchange": exchange * crore,
        "ipft": ipft * crore,
        "sebi": 10 * crore,
        "gst": 0.18 * (exchange + ipft + 10) * crore,
        "dp": 15.34 if selling and value else 0,
    }


def execute(panel, symbol, entry, end, budget, bps):
    if not 0 <= bps < 10000 or budget <= 0 or entry >= end:
        raise ValueError("Invalid execution parameters")
    opening = float(panel.quotes[symbol, entry]["open"])
    closing = float(panel.quotes[symbol, end]["close"])
    buy = opening * (1 + bps / 10000)
    sell = closing * (1 - bps / 10000)
    qty = floor(budget / (buy + sum(charges(entry, buy, False).values())))
    sold = qty * (2 if symbol == "ASHOKLEY" and entry < "2025-07-16" <= end else 1)
    debit = qty * buy
    credit = sold * sell
    costs = charges(entry, debit, False)
    idle = budget - debit - sum(costs.values())
    for k, v in charges(end, credit, True).items():
        costs[k] += v
    gross = sold * closing - qty * opening
    fees = sum(costs.values())
    return dict(
        symbol=symbol,
        entry=entry,
        exit=end,
        budget=budget,
        qty=qty,
        sold=sold,
        buy=buy,
        sell=sell,
        idle=idle,
        **costs,
        fees=fees,
        slippage=gross - (credit - debit),
        gross=gross,
        net=credit - debit - fees,
    )
