# Conditional ranking versus the original adaptive signal

The conditional model improved the historical later-entry comparison by 2.112 percentage points per decision. It still trailed Nifty Auto and had greater dispersion. Retain the original ranking for the pre-announcement study and track the new one experimentally.

| Sample | Model | N | Net return | Excess pp | Wins | Excess SD pp | Rank IC |
|---|---|---:|---:|---:|---:|---:|---:|
| Later-entry holdout | Original | 15 | −1.425% | −2.413 | 4 | 4.553 | −0.139 |
| Later-entry holdout | Conditional | 15 | +0.687% | −0.301 | 5 | 6.961 | −0.018 |
| Quarterly development | Original | 15 | +6.000% | +2.932 | 11 | 7.179 | 0.127 |
| Quarterly development | Conditional | 15 | +3.507% | +0.439 | 7 | 4.296 | 0.128 |

## Test design

The [protocol](../../signals/data/challenge/protocol.txt) and [scorer](../../signals/conditional.py) were fixed before assembling the additional NSE return pairs. Each decision uses only prior completed quarterly outcomes for fitting. Conditional weights average the expanding rank correlation and a local estimate with a four-quarter half-life. A match on direction or volatility doubles a historical observation's local weight per match. Positive strengths receive a 0.02 floor addition before normalization and a 40% cap. The controls use identical inputs and one-stock sizing.

The 116 holdout issuer observations span February 2023 through August 2026 decisions. The 20-session trades fall between quarterly trades. This tests persistence of the preceding issuer snapshot with refreshed momentum and sector conditions. The original issuer universe, calendar and some individual prices were available during development. Three exit dates also appear in the original price file. No holdout return labels feed the fit. Separate outcomes within the same years cannot establish prospective performance or validate the original pre-announcement timing on unseen quarters.

The main scenario follows the [delivery assumptions](../stability/results.md) with ₹100,000 per decision and 5 basis points per side. Means are per window. Net excess subtracts the gross Nifty Auto price return. The conditional strategy averaged 0.332 points of trading costs. At 25 and 50 bp per side its mean excess fell to −0.457 and −0.940 points.

## Attribution

The conditional ranking won five of seven substitutions. August 2023 switched Tata Motors to Escorts for a 22.32-point gain. Removing the best substitution leaves +0.669 points of mean improvement. Removing all of 2023 leaves +0.185. The approximate paired 95% t interval spans −1.80 to +6.02 points assuming independent windows. Both strategies picked Force Motors in August 2025, losing 14.94 points relative to the index.

In seven normal windows conditional excess averaged +2.681 points. In eight stressed windows it averaged −2.909. The new ranking still struggled in stress. On the quarterly development sample it avoided much of the April 2026 loss but missed January's Force Motors gain and replaced three 2025 winners.

Run `python -m signals.challenge --out docs/challenge` to rebuild the [summary](summary.csv), [paired returns](windows.csv), [issuer observations](cases.csv), [orders](orders.csv) and [decision archive](decisions.json). The [NSE source manifest](../../signals/data/challenge/sources.json) contains URLs and hashes for 75 files.
