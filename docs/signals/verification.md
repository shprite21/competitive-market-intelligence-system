# Verification record · 26 December 2026

## Scope

The new Signals workspace, financial filing catalog, offline study and prospective import path were tested in this checkout. The live rollout of third-party research APIs, local dealer quotations and recurring access to model registrations remain outside the measured sample.

## Evidence checks

| Check | Observation |
|---|---|
| Evidence ledger | 157 records across 77 source entries. The local cache reproduced 72 SHA-256 hashes. The remaining five references are four warranty lookups and the Nexon schedule. |
| Model history | Checked 48 monthly nameplate counts against the original dated Top 25 images. Images a1 through a12 in sources.json correspond to release pages sale1 through sale12. |
| Equity prices | Parsed 54 opening and closing pairs again from NSE EQ bhavcopies and index reports. All matched. Checked 249 trading dates against the [NSE calendar](https://nsearchives.nseindia.com/content/circulars/CMTR65587.pdf), including 1 February and 21 October. |
| Filing controls | 15 consolidated rows include prior inputs and realized results. Financial intelligence links each row to its release and page. The code uses the PBT line after applicable exceptional items. |
| Example arithmetic | [Maruti June, p4](https://nsearchives.nseindia.com/corporate/MARUTIASHISH_31072025145652_Results_30June2025.pdf#page=4) gives INR 386,052 million current revenue, 357,794 million prior and 49,435 million PBT. Growth is 7.898% and margin 12.805%. |
| Unit check | [Hyundai September, p9](https://nsearchives.nseindia.com/corporate/HMILNSE_30102025143036_BMOUTCOME.pdf#page=9) gives INR 174,608.22 million current, 172,603.84 million prior and 21,259.63 million PBT. [Mahindra September, p2](https://www.mahindra.com/sites/default/files/2025-11/SEIntimationOutcomeofBoardMeeting.pdf#page=2) reports INR 45,885.40 crore and 6,057.93 crore PBT. |
| Scope change | [Tata December, p22](https://nsearchives.nseindia.com/corporate/NSEBSELETTERFINAL_29012025162602.pdf#page=22) reported INR 113,575 crore revenue. The [March continuing statement, p25](https://nsearchives.nseindia.com/corporate/TATAMOTORSSJS_13052025160310_nsebseletterfinal.pdf#page=25) recasts December to 112,608 crore. Exclude March. June carries March continuing results. |
| Security history | Tata's [demerger](https://nsearchives.nseindia.com/corporate/TATAMOTORSSJS_09102025200440_NSEBSESHAREHOLDERINTIMATION.pdf#page=2) took effect 1 October, with 14 October as the corporate action date and the [symbol change](https://nsearchives.nseindia.com/content/circulars/CML70875.pdf#page=1) on 24 October. September's result is excluded. |

## Software checks

* The full test run passed 161 tests. Seven dependency deprecation warnings came from LangChain Community and Streamlit's pandas integration.
* Two replay outputs matched byte for byte across all 15 portable files. SQLite database bytes are excluded because the archive is append-only. The checked-in report, decision set and CSVs reproduce from the included evidence.
* Tests cover duplicate claims, conflicting vintages, revisions, stale service inputs, missing drivers, peer coverage, pre-release timing, statement scope, negative PBT, archive corruption, frozen registrations and prospective service comparisons. Synthetic test data is confined to unit tests.
* Headless Chrome navigated Overview → Signals, changed the cutoff, selected Tata Motors, downloaded and parsed a four-row decision, switched vehicle months, opened results and tracking, and inspected the pilot filing catalog. No page exceptions were reported.
* Ruff passed for the project and signal code. A checkout-wide check also sees pre-existing untracked scripts under output/ and tmp_report.py with unrelated formatting and lint failures. Those files were preserved. The tracked-file secret scan and git diff whitespace check passed.

Use `python -m signals.audit --cache .tools/sources` only on the original workstation with its raw source cache. The portable package supplies normalized observations, file hashes and links without redistributing the source PDFs or web pages.
