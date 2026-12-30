"""Offline signal research workspace."""

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env", override=False)
load_dotenv(ROOT / "Code" / ".env", override=False)
from auth import require_auth  # noqa: E402
from navigation import render_workspace_toggle  # noqa: E402
from signals.challenge import challenge  # noqa: E402
from signals.forward import PATH, today, tracking  # noqa: E402
from signals.panel import Panel  # noqa: E402
from signals.replay import report, run  # noqa: E402
from signals.stability import SCENARIOS, stability  # noqa: E402
from signals.stability_report import LABELS  # noqa: E402
from signals.store import AREA, AS_OF, CLAIMS, MODELS, VERSION, Ledger  # noqa: E402
from signals.study import study  # noqa: E402

st.set_page_config(page_title="Signals · CMIS", layout="wide")
st.markdown(
    f"<style>{(ROOT / 'styles.css').read_text(encoding='utf8')}</style>", unsafe_allow_html=True
)
require_auth()
render_workspace_toggle("Signals")


def grid(rows, fields=None):
    frame = pd.DataFrame(rows)
    if "signal" in frame:
        frame["signal"] = frame["signal"].replace(
            {
                "issuer_score": "Issuer growth",
                "peer": "Peer margin",
                "swot": "Efficiency gap" if "adaptive" in frame["signal"].values else "SWOT",
                "catalyst": "Product catalyst",
                "intelligence": "Catalyst + price",
                "momentum": "Price momentum",
                "financials": "Financials",
                "financials_swot": "Financials + SWOT",
                "base": "Base score",
                "forecast": "Forecast change",
                "score": "With forecast" if "top_return_pct" in frame else "Share trend",
                "equal_weights": "Equal weights",
                "trailing_share": "Trailing share",
                "retail_growth": "Retail growth",
                "share_change": "Retail share change",
                "legacy": "20% forecast weight",
                "bounded": "Capped forecast",
                "revised": "Revised forecast",
                "revision": "Growth revision only",
                "adaptive_base": "Adaptive without forecast",
                "adaptive": "Adaptive with forecast",
                **{
                    k: LABELS[k]
                    for k in ("two", "three", "regime", "equal", "tilted", "close_call")
                },
            }
        )
    if "method" in frame:
        frame["method"] = frame["method"].replace(
            {
                "company": "Company only",
                "carry": "Carry-forward",
                "cmis": "CMIS with peers",
                "revised": "Revised",
            }
        )
    if fields:
        frame = frame[list(fields)].rename(columns=fields)
    st.dataframe(
        frame.round(3),
        hide_index=True,
        width="stretch",
        height="content",
        column_config={"Source": st.column_config.LinkColumn("Source", display_text="Open ↗")},
    )


def evidence(h):
    rec = data["decisions"][h]
    with st.expander(f"Evidence at cutoff · {len(rec['inputs'])} records"):
        st.caption(f"{rec['cutoff']} · {VERSION} · {h[:12]} · reconstructed {AS_OF}")
        grid(
            [
                {"Fact": k, "Released": f["release"], "Location": f["locator"], "Source": f["url"]}
                for k, f in rec["inputs"].items()
            ]
        )
        st.download_button(
            "Download frozen inputs and scores",
            json.dumps(rec, indent=2),
            f"{h[:12]}.json",
            "application/json",
            key=h,
        )


def selected(name, label):
    days = sorted({r["cutoff"] for r in data[name]})
    day = st.selectbox(label, days, index=len(days) - 1)
    return [r for r in data[name] if r["cutoff"] == day]


def download(name, label):
    st.download_button(
        label, pd.DataFrame(data[name]).to_csv(index=False), name + ".csv", "text/csv"
    )


book = Ledger()
data = run(book)
book.db.close()
st.title("Indian auto signals")
st.caption(
    f"2021–2026 equity study  ·  2025 passenger vehicle pilot  ·  {VERSION}  ·  Research use only"
)
equities, vehicles, results, forward, extended, costs, validation = st.tabs(
    [
        "Equity shortlist",
        "Vehicle comparison",
        "2025 results",
        "Forward tracking",
        "Multi-year study",
        "Risk & costs",
        "Holdout",
    ]
)
with equities:
    rows = selected("equities", "Forecast cutoff · NSE close, IST")
    best = rows[0]
    a, b, c = st.columns(3)
    a.metric("Forecast-enhanced leader", best["symbol"])
    a.caption(f"Score of {best['score']:.1f} / 100")
    b.metric(
        "Revenue growth forecast",
        f"{best['cmis_growth']:.2f}%",
    )
    b.caption(f"{best['forecast_delta']:+.2f} pp vs carry")
    c.metric(
        "Realised excess · 20 sessions",
        f"{best['excess_pp']:+.2f} pp",
    )
    c.caption("Relative to Nifty Auto")
    st.caption(
        f"{len(rows)} eligible issuers · Quarter ended {best['target']} · Open {best['entry']} through close {best['exit']}"
    )
    grid(
        rows,
        {
            "symbol": "Ticker",
            "score": "Score",
            "base": "Base",
            "financials": "Financials",
            "momentum": "Momentum %",
            "return_pct": "Return %",
            "excess_pp": "Excess pp",
            "coverage_pct": "Coverage %",
        },
    )
    for x in data["exclusions"]:
        if x["cutoff"] == best["cutoff"]:
            st.caption(x["reason"])
    st.write("**Issuer scores before and after the forecast**")
    st.bar_chart(
        pd.DataFrame(rows)
        .set_index("symbol")[["base", "score"]]
        .rename(columns={"base": "Base", "score": "With forecast"}),
        stack=False,
        height=210,
        y_label="Score",
    )
    st.subheader("Quarterly forecast")
    issuer = st.selectbox("Inspect issuer", [r["symbol"] for r in rows])
    r = next(item for item in rows if item["symbol"] == issuer)
    st.caption(
        f"{r['isin']} · Prior filing period {r['prior']} · Peers {r['peers']} · Actual released {r['released']}"
    )
    grid(
        [
            {
                "Target": label,
                "Carry %": r["carry_" + k],
                "Company %": r["company_" + k],
                "CMIS %": r["cmis_" + k],
                "Actual %": r["actual_" + k],
                "Error pp": r["cmis_" + k + "_ae"],
            }
            for k, label in (("growth", "Revenue YoY"), ("margin", "PBT margin"))
        ]
    )
    st.write(
        f"**Operating evidence** · {r['operating_line']} dispatches moved {r['operating_yoy']:+.1f}% YoY. Peer volume growth relative to prior revenue growth was {r['peer_pressure']:+.1f} pp after clipping."
    )
    st.write(f"**Generated SWOT** · {r['swot_claim']}")
    st.write(f"**Competitive development** · {r['competitive_event']}")
    st.caption(
        "Product volumes are operating proxies. Group results also reflect other business lines, particularly for M&M and Tata."
    )
    with st.expander("Point contributions and forecast rules"):
        grid(
            rows,
            {
                "symbol": "Ticker",
                "issuer_score_points": "Issuer /40",
                "peer_points": "Peers /25",
                "swot_points": "SWOT /20",
                "intelligence_points": "Intelligence /15",
                "base": "Base",
                "forecast": "Forecast rank /100",
            },
        )
        st.write(
            "The score combines 80% base and 20% forecast-adjustment rank. Intelligence splits evenly between an independent product line and 20-session price momentum. Each group uses percentile ranks."
        )
        st.write(
            "Add 10% of clipped operating growth and subtract 5% of peer pressure from carried growth. PBT margin uses one fifth of this adjustment. Inputs are capped at ±25 pp."
        )
        st.caption(
            "Common pre-release cutoffs keep entry dates aligned. The results tab compares these decisions with alternatives."
        )
    evidence(best["freeze"])
    download("equities", "Export issuer cases")
with vehicles:
    st.subheader("Bengaluru ownership")
    st.caption(
        f"{AS_OF} · Petrol manuals · 3 years / 30,000 km · Partial score covering 50% of planned inputs"
    )
    grid(
        data["ownership"],
        {
            "model": "Model",
            "trim": "Petrol manual",
            "score": "Score",
            "price_inr": "On road ₹",
            "service_inr": "Service ₹",
            "listings": "Listings",
            "km": "3-year km limit",
        },
    )
    st.write(
        "Brezza and Nexon tie. Brezza has the lowest estimated service bill and most listed workshops. Nexon has the lowest estimated on-road price."
    )
    st.caption(
        "City prices and authorised-service directory listings are estimates. National service schedules may differ from Bengaluru quotes. Dealer availability and first registrations remain unverified."
    )
    ownership_frame = pd.DataFrame(data["ownership"]).set_index("model")
    for column, field, title in zip(
        st.columns(2),
        ("price_inr", "service_inr"),
        ("Estimated on-road price", "Scheduled service · 3 years"),
        strict=True,
    ):
        column.write(f"**{title}**")
        column.bar_chart(
            ownership_frame[[field]].rename(columns={field: title}),
            height=225,
            y_label="₹",
            color="#62C8B4",
        )
    with st.expander("Maintenance, warranty and points"):
        grid(
            data["ownership"],
            {
                "model": "Model",
                "parts_inr": "Parts ₹",
                "labour_inr": "Labour ₹",
                "tax": "Tax",
                "consumables": "Consumables",
                "terms": "Warranty basis",
            },
        )
        grid(
            data["ownership"],
            {
                "model": "Model",
                "price_points": "Price /20",
                "service_points": "Cost /15",
                "warranty_points": "Warranty /7.5",
                "workshops_points": "Network /7.5",
                "without_service": "Price only /100",
            },
        )
        st.write(
            "All four standard warranties reach the usage horizon. Nexon uses three annual services and two interim visits. The labour split is estimated. No unscheduled repairs or optional work are included."
        )
    evidence(data["ownership"][0]["freeze"])
    st.subheader("India dealer dispatches")
    st.caption("All variants · Wholesale supply proxy · Share within these four models only")
    cars = selected("dispatch", "Monthly cutoff")
    st.bar_chart(
        pd.DataFrame(cars)
        .set_index("model")[["trailing_share", "future_share"]]
        .rename(columns={"trailing_share": "Trailing", "future_share": "Subsequent"}),
        stack=False,
        height=215,
        y_label="Share %",
    )
    st.write(f"Outcome period runs from {cars[0]['start']} through {cars[0]['end']}.")
    grid(
        cars,
        {
            "model": "Nameplate",
            "score": "Trend score",
            "trailing_share": "Prior %",
            "trend_pp": "Trend pp",
            "future_share": "Future %",
            "change_pp": "Change pp",
            "published": "Published",
        },
    )
    st.caption(
        "Trend compares the latest published share with the preceding two months. Current ownership estimates have no weight in this replay."
    )
    evidence(cars[0]["freeze"])
    download("dispatch", "Export dispatch cases")
with results:
    st.subheader("Forecast error")
    st.caption("Mean absolute error in percentage points · Lower is better")
    st.bar_chart(
        pd.DataFrame(data["forecast_accuracy"])
        .set_index("method")[["growth_mae_pp", "margin_mae_pp"]]
        .rename(columns={"growth_mae_pp": "Revenue growth", "margin_mae_pp": "PBT margin"}),
        stack=False,
        height=220,
        y_label="Error (pp)",
    )
    grid(
        data["forecast_accuracy"],
        {
            "method": "Method",
            "cases": "Cases",
            "growth_mae_pp": "Revenue growth",
            "margin_mae_pp": "PBT margin",
        },
    )
    st.subheader("Stock selection")
    st.caption(
        "Three common 20-session windows · Mean top-pick price returns · IC measures rank agreement"
    )
    grid(
        data["equity_summary"],
        {
            "signal": "Signal",
            "cases": "Cases",
            "top_return_pct": "Return %",
            "auto_pct": "Auto %",
            "top_pp": "Excess pp",
            "positive": "Wins",
            "rank_ic": "Mean IC",
        },
    )
    st.caption(
        "Base uses all four groups. Score adds the forecast. Price changes exclude dividends, taxes and trading costs. The small sample cannot establish a repeatable edge."
    )
    st.subheader("Dispatch share change")
    grid(
        data["dispatch_summary"],
        {
            "signal": "Signal",
            "windows": "Windows",
            "cases": "Cases",
            "top_pp": "Top change pp",
            "positive": "Gains",
            "rank_ic": "Mean IC",
        },
    )
    st.caption(
        "Six overlapping windows. Local registrations and historical service lift have zero eligible observations."
    )
    st.download_button("Download study report", report(data), "results.md", "text/markdown")
    download("equity_windows", "Export all stock comparisons")
    download("dispatch_windows", "Export all vehicle comparisons")
with forward:
    st.subheader("First registrations")
    st.caption(f"{AREA} · Model-wide, all variants · Next three complete months")
    if PATH.exists():
        live = Ledger(PATH)
        history = tracking(live, today())
        if history["observations"]:
            grid(history["observations"])
        if history["rankings"]:
            grid(history["rankings"])
        if history["service_test"]:
            st.write("Matched service comparison")
            grid(history["service_test"])
        for _, rec in live.archived("forecast"):
            st.write(f"Issuer forecasts frozen {rec['cutoff']}")
            grid(rec["rows"])
        live.db.close()
    else:
        grid(
            data["ownership"],
            {
                "model": "Model",
                "score": "Ownership score",
                "start": "From",
                "end": "Through",
                "status": "Outcome",
            },
        )
    st.caption(
        "The initial ownership rank has no registration baseline. Import reviewed monthly first registrations and updated terms locally to publish new ranks."
    )
    st.code("python -m signals.forward --import-file reviewed.jsonl --publish")
    with st.expander("Review a strategic claim for the next issuer forecast"):
        st.write(
            "SWOT studies competitive position. Strengths and weaknesses describe internal capabilities. Opportunities and threats describe outside conditions."
        )
        research = st.session_state.get("report_markdown", "")
        if research:
            st.text(research)
        st.caption(
            "Use an independent event from Overview or News. Keep the same event ID across repeated reports. Only matched peer sets affect a forward score."
        )
        company = st.selectbox("Listed issuer", list(MODELS))
        category = st.selectbox("Assessment", list(CLAIMS))
        day = st.date_input("Event and publication date", max_value="today").isoformat()
        ref = st.text_input("Stable event ID")
        url = st.text_input("Source URL")
        locator = st.text_input("Source paragraph or page")
        excerpt = st.text_area("Checked source excerpt")
        statement = st.text_area("Strategic claim")
        explanation = st.text_input("How does the event affect this issuer?")
        reviewed = st.checkbox(
            "I checked the original evidence, its date and direction. This event is independent of the scored inputs."
        )
        if (
            reviewed
            and url.startswith("https://")
            and all(x.strip() for x in (ref, locator, excerpt, statement, explanation))
        ):
            claim = {
                "id": f"claim/{company}/{day}",
                "kind": "claim",
                "entity": company,
                "period": day,
                "effective": day,
                "release": day,
                "source": "CMIS review",
                "url": url,
                "locator": locator,
                "verified": True,
                "values": {
                    "type": category,
                    "claim": statement,
                    "exposure": explanation,
                    "excerpt": excerpt,
                    "fact_id": "event/" + ref.strip(),
                },
            }
            st.download_button(
                "Export reviewed claim",
                json.dumps(claim) + "\n",
                "reviewed.jsonl",
                "application/x-ndjson",
            )
            st.code("python -m signals.forward --import-file reviewed.jsonl")

with extended:
    panel = study()
    st.subheader("Auto manufacturers · 2021–2026")
    st.caption(
        "11 issuers · 23 pre-announcement windows · 175 observations. The expanded score uses manufacturer retail data and an expense-efficiency proxy. The 2025 pilot keeps its original model-level inputs."
    )
    selected_period = st.radio(
        "Comparison period", ["All windows", "After 8 warm-up windows", "By year"], horizontal=True
    )
    if selected_period == "By year":
        year = st.selectbox(
            "Decision year", sorted({x["year"] for x in panel["yearly"]}, reverse=True)
        )
        stats = [x for x in panel["yearly"] if x["year"] == year]
        errors = [x for x in panel["annual_errors"] if x["year"] == year]
    elif selected_period == "All windows":
        stats, errors = panel["summary"], panel["accuracy"]
    else:
        stats, errors = panel["after_warmup"], panel["errors_after_warmup"]
    a, b, c = st.columns(3)
    for col, label, signal in [
        (a, "20% forecast weight", "legacy"),
        (b, "Capped forecast", "bounded"),
        (c, "Adaptive without forecast", "adaptive_base"),
    ]:
        stat = next(r for r in stats if r["signal"] == signal)
        col.metric(label, f"{stat['top_pp']:+.2f} pp")
        col.caption(f"{stat['positive']} of {stat['windows']} windows beat Nifty Auto")
    st.write(
        "**Stock selection** · Mean top-pick price return and excess over Nifty Auto across 20 trading sessions"
    )
    grid(
        stats,
        {
            "signal": "Signal",
            "cases": "Cases",
            "top_return_pct": "Top %",
            "auto_pct": "Auto %",
            "top_pp": "Excess pp",
            "positive": "Wins",
            "rank_ic": "Mean IC",
        },
    )
    st.caption(
        "Gross returns before costs. The adaptive scores use the base during warm-up, then learn from earlier completed windows. Their leaders differ in January 2026 on the corrected calendar. See Risk & costs for the net comparison."
    )
    st.write("**Pre-announcement forecasts** · Mean absolute error in percentage points")
    grid(
        errors,
        {
            "method": "Method",
            "cases": "Cases",
            "growth_mae_pp": "Revenue growth",
            "margin_mae_pp": "Pre-tax margin",
        },
    )
    st.write("**Mean gross excess by signal · selected period**")
    st.bar_chart(
        pd.DataFrame(stats).set_index("signal")[["top_pp"]].rename(columns={"top_pp": "Excess"}),
        height=260,
        y_label="pp",
    )
    st.subheader("Inspect a decision")
    days = sorted(
        {
            x["cutoff"]
            for x in panel["cases"]
            if (selected_period != "By year" or x["cutoff"][:4] == year)
            and (selected_period != "After 8 warm-up windows" or x["cutoff"] >= "2023-04")
        }
    )
    day = st.selectbox("Decision close", days, index=len(days) - 1)
    cases = sorted(
        [x for x in panel["cases"] if x["cutoff"] == day], key=lambda r: -r["adaptive_base"]
    )
    archive = panel["decisions"][cases[0]["freeze"]]
    st.caption(
        f"Entry {cases[0]['entry']} · Exit {cases[0]['exit']} · {archive['training_windows']} earlier windows"
    )
    grid(
        cases,
        {
            "symbol": "Issuer",
            "base": "Base",
            "legacy": "Legacy",
            "bounded": "Cap only",
            "adaptive_base": "Adaptive",
            "adaptive": "With forecast",
            "return_pct": "Return %",
            "excess_pp": "Excess pp",
        },
    )
    grid(
        cases,
        {
            "symbol": "Issuer",
            "released": "Release",
            "carry_growth": "Carry %",
            "cmis_growth": "Legacy %",
            "revised_growth": "Revised %",
            "actual_growth": "Actual growth %",
            "revised_margin": "Margin %",
            "actual_margin": "Actual margin %",
        },
    )
    with st.expander("Evidence, exclusions and weights"):
        sources = Panel().sources
        for r in cases:
            st.markdown(
                f"**{r['symbol']}** · [Prior filing]({sources[r['financial_source']]['url']}) · [Retail release]({sources[r['retail_source']]['url']}) · [Actual filing]({sources[r['outcome_source']]['url']})"
            )
        st.json(archive.get("weights", {"status": "Warm-up"}))
        excluded = [r for r in panel["excluded"] if r["cutoff"] == day]
        if excluded:
            grid(excluded)
        st.download_button(
            "Export multi-year decision",
            json.dumps(archive, indent=2),
            day + ".json",
            "application/json",
        )
    st.download_button(
        "Export all issuer observations",
        pd.DataFrame(panel["cases"]).to_csv(index=False),
        "auto-cases.csv",
        "text/csv",
    )

with costs:
    st.subheader("Adaptive portfolios after costs")
    st.caption(
        "15 decisions after warm-up · April 2023 – October 2026 · ₹1 lakh per window · 20 sessions · Whole shares"
    )
    replay = stability(panel)
    bps = st.radio("Slippage per side in basis points", SCENARIOS, index=1, horizontal=True)
    summary = {
        r["signal"]: r for r in replay["summary"] if r["period"] == "active" and r["bps"] == bps
    }
    groups = [r for r in replay["groups"] if r["bps"] == bps]
    daily = [r for r in replay["windows"] if r["active"] and r["bps"] == bps]
    for col, s in zip(st.columns(3), ("adaptive", "tilted", "three"), strict=True):
        m = summary[s]
        col.metric(LABELS[s] + " · net excess", f"{m['net_pp']:+.2f} pp")
        col.caption(
            f"{m['wins']} / 15 wins · Worst {m['worst_pp']:.2f} pp · SD {m['dispersion_pp']:.2f} pp"
        )
    st.write("**Net excess over Nifty Auto by decision**")
    series = pd.DataFrame([r for r in daily if r["signal"] in ("adaptive", "tilted")])
    graph = series.pivot(index="cutoff", columns="signal", values="net_pp").rename(columns=LABELS)
    st.bar_chart(graph, stack=False, height=265, y_label="Percentage points")
    st.caption(
        "50/25/25 allocates half to the leader and a quarter to each of the next two. It reduced the worst shortfall and also gave up upside. The rule was designed after reviewing this sample."
    )
    choice = st.radio(
        "Compare by", ["Year", "Market stress", "Trend", "Volatility", "All rules"], horizontal=True
    )
    metrics = {
        "signal": "Portfolio",
        "windows": "N",
        "wins": "Wins",
        "net_pct": "Net %",
        "auto_pct": "Index %",
        "net_pp": "Excess pp",
        "worst_pp": "Worst pp",
        "dispersion_pp": "SD pp",
        "drag_pp": "Cost pp",
    }
    if choice == "All rules":
        grid(list(summary.values()), metrics)
    else:
        key = {
            "Year": "year",
            "Market stress": "regime",
            "Trend": "direction",
            "Volatility": "volatility",
        }[choice]
        subset = [
            r
            for r in groups
            if r["field"] == key and r["signal"] in ("adaptive", "tilted", "three", "regime")
        ]
        grid(sorted(subset, key=lambda r: r["group"], reverse=True), dict(group=choice, **metrics))
    st.caption(
        "Stress means a negative trailing 60-session index return or 20-session volatility above the trailing 252-session level. Market switch buys three stocks during stress and two otherwise."
    )
    with st.expander("Why 2026 changed"):
        st.write(
            "The earlier calendar missed special trading days and included a holiday. Correcting the January 2024 exit changed the weights learned for January 2026. Force Motors narrowly displaced Eicher. The October 2026 exit also moved two days earlier. The figures below isolate the calendar change using fractional shares before costs."
        )
        grid(
            [r for r in replay["audit"] if r["cutoff"] >= "2025"],
            {
                "cutoff": "Decision",
                "old_pick": "Previous",
                "pick": "Corrected",
                "old_pp": "Old pp",
                "corrected_pp": "Corrected pp",
                "gap": "Score gap",
                "regime": "Market",
            },
        )
    with st.expander("Execution details and downloads"):
        st.write(
            "Returns use the next open and the twentieth close, with slippage, delivery taxes, exchange fees and a flat ₹15.34 depository charge per stock sold. No brokerage, interest or dividends. The index is gross. Residual cash stays idle. A win means beating the index. SD measures variation in excess returns."
        )
        grid(
            [r for r in daily if r["signal"] == "tilted"],
            {
                "cutoff": "Decision",
                "stocks": "Ranks 1–3",
                "cash_pct": "Cash %",
                "whole_pct": "Gross %",
                "fee_pp": "Fees pp",
                "slip_pp": "Slippage pp",
                "net_pct": "Net %",
                "net_pp": "Excess pp",
            },
        )
        for file, rows in (
            ("windows", daily),
            (
                "orders",
                [
                    r
                    for r in replay["orders"]
                    if r["bps"] == bps and r["cutoff"] >= daily[0]["cutoff"]
                ],
            ),
        ):
            st.download_button(
                "Download " + file,
                pd.DataFrame(rows).to_csv(index=False),
                f"{file}-{bps}bp.csv",
                "text/csv",
            )

with validation:
    st.subheader("Conditional ranking · historical holdout")
    st.caption(
        "15 separate later-entry windows · February 2023 – August 2026 · ₹1 lakh per decision · 5 bp slippage per side plus delivery fees"
    )
    comparison = challenge(panel)
    paired = pd.DataFrame(
        [r for r in comparison["windows"] if r["sample"] == "holdout" and r["bps"] == 5]
    ).set_index("cutoff")
    series_names = {"adaptive_pp": "Original", "conditional_pp": "Conditional"}
    st.write("**Net excess over Nifty Auto by decision**")
    st.bar_chart(
        paired[list(series_names)].rename(columns=series_names),
        stack=False,
        height=290,
        y_label="Excess (pp)",
    )
    grouped = pd.DataFrame([r for r in comparison["summary"] if r["sample"] == "holdout"])
    left, right = st.columns(2)
    labels = {"adaptive": "Original", "conditional": "Conditional"}
    left.write("**Market conditions · mean net excess**")
    left.bar_chart(
        grouped[(grouped.bps == 5) & grouped.group.isin(["normal", "stress"])]
        .pivot(index="group", columns="model", values="net_pp")
        .rename(columns=labels),
        stack=False,
        height=230,
        y_label="pp",
    )
    right.write("**Slippage sensitivity · mean net excess**")
    right.line_chart(
        grouped[grouped.group == "all"]
        .pivot(index="bps", columns="model", values="net_pp")
        .rename(columns=labels),
        height=230,
        x_label="Basis points per side",
        y_label="pp",
    )
    st.write("**How the new signal changed its weights**")
    weight_history = pd.DataFrame(
        {
            r["cutoff"]: r["weights"]["conditional"]
            for r in comparison["decisions"].values()
            if r["sample"] == "holdout"
        }
    ).T
    st.line_chart(
        (100 * weight_history).rename(
            columns={
                "issuer_score": "Growth",
                "swot": "Efficiency",
                "peer": "Relative margin",
                "momentum": "Momentum",
                "revision": "Forecast revision",
            }
        ),
        height=260,
        y_label="Weight %",
    )
    st.write(
        "The new rule gives more weight to recent quarters with similar sector trends and volatility. Each factor is capped at 40%. Both models buy one stock."
    )
    grid(
        [r for r in comparison["summary"] if r["sample"] == "holdout" and r["bps"] == 5],
        {
            "group": "Period",
            "model": "Model",
            "windows": "N",
            "net_pct": "Net %",
            "net_pp": "Excess pp",
            "wins": "Wins",
            "sd_pp": "SD pp",
            "ic": "Rank IC",
        },
    )
    st.caption(
        "These trades start after the original quarterly positions close. The observed improvement depends heavily on 2023. Neither model beat Nifty Auto overall. The original pre-announcement windows were already used in development."
    )
    st.download_button(
        "Download paired returns",
        pd.DataFrame(comparison["windows"]).to_csv(index=False),
        "paired.csv",
        "text/csv",
    )
