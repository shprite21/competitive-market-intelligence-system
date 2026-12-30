# How to reproduce the CMIS passenger vehicle study

This is a historical reconstruction prepared on 26 December 2026. It tests whether observable competitive information adds to financial and momentum rankings. The contribution is an inspectable link between model evidence, ownership costs, company forecasts and investment research. The study makes no claim of a world first. No model was fitted to the 2025 returns. Rules, issuers and coverage were chosen retrospectively, so this is exploratory evidence.

## Reproduction

From the checkout with Python 3.11 or newer, run the following commands. The audit, scoring and evaluation use the standard library.

```sh
python -m signals.audit
python -m signals.replay --out .cmis/replay
python -m pytest tests/test_signals.py -q
python -m streamlit run app.py
```

The dashboard and tests use the packages in requirements.txt. In Signals choose a cutoff, open the evidence panel and download its JSON. The keys of decisions.json are SHA-256 digests of the canonical, sorted JSON decision objects. They include the rule version, cutoff, source vintages and scores. The replay serializes decisions before joining outcomes. The SQLite file holds the same inputs and decisions. Repeated identical inputs produce identical decision keys. The CSV cases point to the corresponding keys in the archive.

The public evidence bundle lives in signals/data. Each row in evidence.jsonl has an ID, entity, period, effective date, release date, local observation date, verification flag, location, normalized values and a key into sources.json. Quote amounts use INR or index points. Financial amounts use INR crore. Product volumes count units. All dates refer to India. Price bars at a cutoff use that session's completed close. Other features in this study were published before the cutoff day. The reconstruction uses public release dates. Prospective snapshots also require actual local receipt by the cutoff. Conflicting values for one vintage are rejected. Later releases create separate vintages. Outcome evaluation uses the first release.

## Pre-announcement test

The fixed comparison covers calendar quarters ending March, June and September 2025. December 2024 supplies prior information. December 2025 results fall outside the announcement year. All issuers in a window share a decision time of 15:30 IST. This replaces the proposed individual T−2 timing, which would mix trading windows and require historical board schedule revisions. No scheduled date is inferred from the actual reporting date.

| Decision | Prior quarter | First eligible trade | 20th close | Results in sample |
|---|---|---|---|---|
| 15 Apr | Dec 2024 | 16 Apr | 15 May | Maruti, Hyundai, M&M |
| 15 Jul | Mar 2025 | 16 Jul | 12 Aug | Maruti, Hyundai, M&M, Tata Motors |
| 27 Oct | Jun 2025 | 28 Oct | 25 Nov | Maruti, Hyundai, M&M |

The April Hyundai result was released on 16 May, after the trade window ended. The outcome is a fixed-horizon price test and can end before results. All entries precede release. The sample contains ten of twelve possible cases. Comparability screening is retrospective. Define the investable cohort prospectively before treating these findings as tradable.

* Revenue growth is 100 × (quarterly revenue from operations / year-ago comparable revenue − 1). Pre-tax margin is 100 × reported signed PBT / revenue from operations. Use consolidated scope for both. One crore equals ten million INR.
* Carry repeats each issuer's previous comparable growth and margin. Company-only adds 0.10 × own operating growth to growth and 0.02 × own operating growth to margin. Operating growth is last-month YoY unit growth of one other product line, clipped to ±25 percentage points.
* Peer pressure is the median across other eligible issuers of their operating growth minus their last reported revenue growth, clipping each difference to ±25. CMIS subtracts 0.05 × pressure from the company-only growth forecast and 0.01 × pressure from the margin forecast. The coefficients are simple judgement calls. This assumes unusually rapid rival expansion puts pressure on the issuer. A single product is a weak proxy for consolidated earnings.
* Compare mean absolute errors in percentage points on identical observations. The two adjustments are proportional, so they represent one source of predictive information. They enter the stock overlay once.

| Issuer | SWOT model | Operating proxy | Separate product catalyst |
|---|---|---|---|
| Maruti Suzuki India | Brezza | Swift | Ertiga |
| Hyundai Motor India | Venue | Creta | Exter |
| Mahindra & Mahindra | XUV 3XO | Scorpio | Thar |
| Tata Motors group | Nexon | Punch | Tiago |

## Stock ranking

Within a decision, scale each measure to 100 × (average ascending rank − 1) / (number of eligible peers including self − 1). Equal values share points. The base weights are 40% last reported revenue growth, 25% pre-tax margin gap to the other issuers' median, 20% generated SWOT and 15% other CMIS intelligence. A missing required group excludes that issuer. The dashboard's 100% coverage describes these specified features for eligible issuers. It does not measure completeness of a company's business disclosures.

SWOT studies strategic position. The internal assessment uses growth or decline in the focal nameplate's first-to-last month dispatches. Median rival growth signals an external threat and decline suggests an opportunity. Score the difference in growth rates once. The archived excerpt is the two checked table cells per model, identified by release, nameplate and count. The assessment is generated from those cells. This is a narrow quantitative proxy for competitive pressure. Current AI reports, unverified sentiment and today's news cannot enter the reconstruction.

The intelligence group averages the separate catalyst line's quarter-end monthly YoY dispatch percentile and 20-session close-to-close price momentum percentile. Product line choices were limited by publication coverage. Business exposure differs sharply across issuers, especially M&M's farm and other operations and Tata's international businesses. No rupee exposure is inferred from one model. Service estimates lack measured issuer exposure and receive zero stock weight.

Financials and financials plus SWOT rescale included weights to one. Equal weights assigns 25% to each base group as a sensitivity check. The enhanced score is 80% base plus 20% percentile of the forecast growth adjustment over carry. The issuer's carried revenue level gets no second vote. The leader of a tied rank is an equally weighted basket. Each comparison uses identical windows and issuers.

Returns are 100 × (20th close / first open − 1). Excess subtracts the simultaneous Nifty Auto price-index return. A second comparison subtracts the mean return of holding every eligible issuer from that open. These are gross price changes, excluding dividends, tax, fees, spreads and slippage. No Tata holding crosses the demerger. IC is Spearman correlation with forward excess return within a window. Report the arithmetic mean across windows and the range of individual excess returns. Three windows give no reliable evidence of persistence. No annualization is appropriate.

## Vehicle test and service scope

The approved fallback uses the dated [Auto Punditz reports](https://www.autopunditz.com/post/top-25-selling-cars-in-india-for-october-2025). All four nameplates are present in every 2025 monthly table. Sales here mean national manufacturer-to-dealer dispatches, including other fuels and transmissions. Treat Vitara Brezza as Brezza, XUV 3XO spellings as one nameplate, and Venue across its generation change as the published Venue series. No variant retail conclusion follows.

At each April–September month-end, sum each model's last three published calendar months and divide by the four-model total. The latest available month is the month before the decision. The baseline ranks trailing share. The signal ranks latest share minus the pooled share in the preceding two months. The realized outcome subtracts the three-month trailing share from share over the next three complete months. The decision month is deliberately skipped. Use the same four names throughout. Adjacent tests share observations. December dispatches were released on 9 January 2026 and only used as labels. A missing model invalidates a window.

For new Bengaluru decisions, count first registrations across KA01 through KA05, all variants of these four nameplates, using the same share calculation and a common release lag. Recurring access to [VAHAN](https://analytics.parivahan.gov.in/analytics/vahanpublicreport) or the [Karnataka extract](https://dataful.in/datasets/22707/) remains unconfirmed. The first ownership-only decision has no registration baseline. Later observations cannot manufacture a missing baseline for it.

| Group | Weight | Rule |
|---|---:|---|
| Adoption | 40% | Share trend as above |
| Price | 20% | Lower comparable Bengaluru on-road estimate |
| Service | 15% | Lower national scheduled cost over 36 months at 10,000 km/year |
| Warranty | 7.5% | Fraction of this use horizon covered, capped at one |
| Workshops | 7.5% | Higher count of directory-listed authorised city workshops |
| Availability | 10% | Documented dealer availability for the chosen trim |

Only groups available for every model are included, then the retained weight is rescaled. Each active group's points are exported before rescaling. Listings measure directory presence, without confirming operating status, distance or capacity. All warranties cover this usage horizon on headline terms. Wear, exclusions and dealer-specific costs can differ. The four CarWale on-road estimates use the selected petrol manuals as listed on the observation date. Brezza uses the LXi 1.5L. The V3Cars Brezza estimate is petrol-wide. Venue uses the HX 2 1.2L, XUV 3XO the MX1 1.2 turbo and Nexon the Smart 1.2 turbo. Generation-specific service applicability is unconfirmed.

V3Cars scheduled parts and labour totals reconcile to the listed visits. For Nexon the [January 2026 maintenance breakdown](https://www.mycarhelpline.com/index.php?Itemid=91&id=621&option=com_easyblog&view=entry) uses annual or distance deadlines. Apply the annual deadlines at this mileage. Add INR 3,150, 7,600 and 8,200 plus two interim INR 900 visits. The estimated labour component assumes two INR 2,400 major services plus those interim visits. The higher-cost annual schedule is a scenario, subject to confirmation. See ownership.csv for tax, consumable and warranty limitations. The national estimates are not local dealer quotes. The observation date is the conservative usable date for current pages. Ownership terms expire after 90 days.

## Forward collection

Run `python -m signals.forward --import-file reviewed.jsonl` to append checked rows to .cmis/forward.sqlite. Use the evidence.jsonl schema, include an HTTPS url, and set verified only after checking the original. The importer records today's receipt date. Monthly registration rows use kind registration, the canonical model name as entity, month-end dates for period and effective, actual release date, and values containing integer units and the exact area string `Bengaluru KA01,KA02,KA03,KA04,KA05`. The ID always joins kind, entity and period with slashes. Supply all four counts per month. Retain release and observation vintages when revising a row.

Run `python -m signals.forward --publish` to freeze the first eligible comparison for the month. Use `python -m signals.forward` after adding observations to see pending, missing and published windows and matched service ablations. The dashboard reads the same local register. A new comparison needs current terms or a complete trailing series. Inputs older than their eligibility window are withheld.

Forward issuer forecasts need reviewed prior filings, operating and catalyst pairs, dispatch rows, closing prices and a calendar of at least 21 sessions through the completed cutoff. Run `python -m signals.forward --quarter YYYY-MM-DD --sessions days.txt --publish` after the close before results. Use the completed quarter-end date. Confirm that no release has occurred and that the universe and accounting scope remain comparable. The tool checks imported releases only. Use TATA as the stable local ID and TMPV for quotes after the symbol change. A new scope requires comparable continuing figures.

To review an independent Overview or News finding, use Forward tracking. Export a checked excerpt, direction, stable event ID and issuer exposure. Import each JSONL before publication. Keep one consolidated review per issuer and publication day. Repeated event IDs count once per issuer. Claims from source URLs already used for a quantitative driver are suppressed. When every peer has reviewed claims in the target quarter, their mean directional score shares the SWOT weight equally with the quantitative assessment. Strength or opportunity earns 100, weakness or threat 0, and a checked neutral assessment 50. This optional qualitative feature has no 2025 test rows. Missing coverage leaves the original strategic proxy intact.
