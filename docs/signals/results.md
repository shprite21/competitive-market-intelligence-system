# CMIS · Indian passenger vehicles | cmis-pv-1.0

Reconstructed on 2026-12-26. These are historical calculations. No trades were placed.
See [study design and source checks](methodology.md) for eligibility and definitions.
The accompanying CSVs contain unrounded [issuer cases](equities.csv),
[model cases](dispatch.csv), [equity windows](equity_windows.csv) and [ownership inputs](ownership.csv).

## Earnings released during 2025

Mean absolute errors in percentage points on identical consolidated issuer-quarters.

| Estimate | Cases | Revenue growth MAE | PBT margin MAE |
|---|---|---|---|
| carry | 10 | 4.126 | 1.610 |
| company | 10 | 4.221 | 1.480 |
| cmis | 10 | 4.229 | 1.456 |

| Cutoff IST | Issuer | Release | Carry % | Own % | CMIS % | Growth % | Carry % | Own % | CMIS % | Margin % |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-04-15 | MARUTI | 2025-04-25 | 15.670 | 16.953 | 17.301 | 6.366 | 12.192 | 12.448 | 12.518 | 12.018 |
| 2025-04-15 | M&M | 2025-05-05 | 17.737 | 16.920 | 16.714 | 20.389 | 12.280 | 12.117 | 12.076 | 10.865 |
| 2025-04-15 | HYUNDAI | 2025-05-16 | -1.344 | -0.371 | 0.325 | 1.523 | 9.387 | 9.581 | 9.721 | 12.126 |
| 2025-07-15 | M&M | 2025-07-30 | 20.389 | 20.741 | 21.991 | 22.766 | 10.865 | 10.935 | 11.185 | 12.422 |
| 2025-07-15 | HYUNDAI | 2025-07-30 | 1.523 | 1.212 | 2.462 | -5.370 | 12.126 | 12.064 | 12.314 | 11.255 |
| 2025-07-15 | MARUTI | 2025-07-31 | 6.366 | 4.449 | 5.293 | 7.898 | 12.018 | 11.635 | 11.803 | 12.805 |
| 2025-07-15 | TATAMOTORS | 2025-08-08 | 0.395 | -2.105 | -1.262 | -2.516 | 9.627 | 9.127 | 9.295 | 5.326 |
| 2025-10-27 | M&M | 2025-11-04 | 22.766 | 25.266 | 24.971 | 21.747 | 12.422 | 12.922 | 12.863 | 13.202 |
| 2025-10-27 | MARUTI | 2025-10-31 | 7.898 | 7.471 | 6.759 | 13.071 | 12.805 | 12.720 | 12.578 | 10.248 |
| 2025-10-27 | HYUNDAI | 2025-10-30 | -5.370 | -3.509 | -3.317 | 1.161 | 11.255 | 11.627 | 11.665 | 12.176 |

## Equity selection

The score row includes the forecast. Base excludes it. Each window has equal weight.
Top return and Nifty Auto are gross price changes from next open to session 20 close.
Excess is the difference in percentage points. The range shows individual window excess.
Positive counts wins over the index. IC is mean within-window Spearman correlation.

| Signal | Windows | Cases | Top % | Auto % | Excess pp | vs basket pp | Positive | IC | Min pp | Max pp |
|---|---|---|---|---|---|---|---|---|---|---|
| issuer_score | 3 | 10 | 7.813 | 4.004 | 3.809 | 3.181 | 3 | 0.667 | 1.412 | 6.344 |
| peer | 3 | 10 | 5.807 | 4.004 | 1.804 | 1.175 | 2 | 0.067 | -3.481 | 6.344 |
| swot | 3 | 10 | 4.807 | 4.004 | 0.804 | 0.175 | 2 | 0.100 | -1.802 | 3.673 |
| catalyst | 3 | 10 | 7.813 | 4.004 | 3.809 | 3.181 | 3 | 0.633 | 1.412 | 6.344 |
| intelligence | 3 | 10 | 5.098 | 4.004 | 1.094 | 0.465 | 2 | 0.227 | -1.802 | 3.673 |
| momentum | 3 | 10 | 4.723 | 4.004 | 0.720 | 0.091 | 2 | -0.167 | -1.802 | 2.549 |
| financials | 3 | 10 | 7.813 | 4.004 | 3.809 | 3.181 | 3 | 0.667 | 1.412 | 6.344 |
| financials_swot | 3 | 10 | 7.813 | 4.004 | 3.809 | 3.181 | 3 | 0.600 | 1.412 | 6.344 |
| base | 3 | 10 | 7.813 | 4.004 | 3.809 | 3.181 | 3 | 0.600 | 1.412 | 6.344 |
| forecast | 3 | 10 | 5.414 | 4.004 | 1.411 | 0.782 | 2 | 0.433 | -0.853 | 3.673 |
| score | 3 | 10 | 5.098 | 4.004 | 1.094 | 0.465 | 2 | 0.267 | -1.802 | 3.673 |
| equal_weights | 3 | 10 | 5.098 | 4.004 | 1.094 | 0.465 | 2 | 0.267 | -1.802 | 3.673 |

### Forecast-enhanced shortlist

| Cutoff | Top | Return % | Auto % | Excess pp | IC |
|---|---|---|---|---|---|
| 2025-04-15 | MARUTI | 10.061 | 11.863 | -1.802 | -0.500 |
| 2025-07-15 | M&M | 3.449 | -0.224 | 3.673 | 0.800 |
| 2025-10-27 | M&M | 1.784 | 0.372 | 1.412 | 0.500 |

### Exclusions

| Cutoff | Reason |
|---|---|
| 2025-04-15 | Tata excluded for discontinued operations |
| 2025-10-27 | Tata excluded for demerger |

## India dealer dispatches in 2025

Wholesale volumes cover all variants of the four nameplates. Six overlapping tests use
the last three published months and the next three complete calendar months.
The score ranks recent share changes. Positive counts top picks gaining share.
December units were published in January 2026 and used only as outcomes.

| Signal | Windows | Cases | Top change pp | Positive | IC | Min pp | Max pp |
|---|---|---|---|---|---|---|---|
| trailing_share | 6 | 24 | -7.087 | 1 | -0.167 | -13.640 | 0.913 |
| score | 6 | 24 | 0.152 | 5 | 0.100 | -12.106 | 5.688 |

| Cutoff | Signal | Top | Share change pp | IC |
|---|---|---|---|---|
| 2025-04-30 | trailing_share | Nexon | -1.960 | 0.000 |
| 2025-04-30 | score | Brezza | 3.561 | 0.400 |
| 2025-05-31 | trailing_share | Brezza | 0.913 | 0.200 |
| 2025-05-31 | score | Brezza | 0.913 | 0.800 |
| 2025-06-30 | trailing_share | Brezza | -6.752 | -0.200 |
| 2025-06-30 | score | XUV 3XO | 0.098 | -0.800 |
| 2025-07-31 | trailing_share | Brezza | -12.106 | -0.400 |
| 2025-07-31 | score | Brezza | -12.106 | -1.000 |
| 2025-08-31 | trailing_share | Brezza | -13.640 | -0.200 |
| 2025-08-31 | score | Venue | 2.757 | 0.800 |
| 2025-09-30 | trailing_share | Brezza | -8.977 | -0.400 |
| 2025-09-30 | score | Nexon | 5.688 | 0.400 |

## Bengaluru ownership estimates on 2026-12-26

Petrol manuals, three years at 10,000 km per year. City on-road estimates and
directory counts are local. Scheduled costs are India-level estimates.
The Nexon calculation uses annual service deadlines and two paid minor visits.
The partial score retains 50% of the planned weight and rescales it to 100.

| Model | Trim | On road INR | Service INR | Listings | Warranty km | Score | Price only | Registration window |
|---|---|---|---|---|---|---|---|---|
| Brezza | LXi 1.5L MT | 1029000 | 8371 | 45 | 100000 | 52.500 | 0.000 | pending |
| Nexon | Smart 1.2L turbo 5MT | 897000 | 20750 | 28 | 100000 | 52.500 | 100.000 | pending |
| Venue | HX 2 1.2L 5MT | 974000 | 10544 | 34 | Unlimited | 50.833 | 33.333 | pending |
| XUV 3XO | MX1 1.2L turbo MT | 956000 | 13075 | 19 | Unlimited | 44.167 | 66.667 | pending |

There are zero matched Bengaluru first-registration windows and zero historical
service ablations. No retail prediction or maintenance lift is established.
Three earnings windows and overlapping vehicle periods provide descriptive evidence only.
