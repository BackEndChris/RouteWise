# Public-page evidence summary

Latest recorded research day: 2026-10-25.

Displayed amounts below have unverified party/class and no checkout verification.
Coach minima and dated rail examples are different evidence types; they are not comparable quotes.

- Cities: 20; fixed routes: 20; route/mode checks: 40.
- Fare rows: 49; by mode: {'train': 40, 'bus': 9}.
- Observation statuses: {'future_travel_display': 20, 'older_snapshot': 15, 'undated_price': 9, 'past_travel_date': 5}.
- Attempt statuses: {'fare_displayed': 23, 'page_unavailable': 16, 'redirect_without_route_fare': 1}.
- Observed research dates: 2026-10-22, 2026-10-23, 2026-10-24, 2026-10-25.

- Comparison to previous day (where recorded): {'newly_retrieved_after_missing': 3, 'different_departure_set': 14, 'repeated_display': 30, 'undated_headline_changed': 2}.

## Route panel

EUR amounts are the range of displayed example amounts, not a market prediction interval.

| ID | Direction | Group | ORS km | Band | Rail displayed EUR (unique rows) | Coach from EUR | Caveats |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| R01 | Leipzig -> Dresden | high_high | 111.3 | short | 9.99-23.10 (3) | 8.48 | regional/other services present |
| R02 | Köln -> Frankfurt am Main | high_high | missing | unknown | 28.94-47.99 (3) | not obtained | ORS unavailable |
| R03 | München -> Stuttgart | high_high | 212.4 | short | 14.99-56.99 (3) | 12.98 |  |
| R04 | Hamburg -> Berlin | high_high | 287.7 | medium | 22.99-54.99 (2) | 12.98 |  |
| R05 | Düsseldorf -> Leipzig | high_high | 482.8 | medium | 56.99-89.99 (3) | 25.97 | older_snapshot |
| R06 | Frankfurt am Main -> Dresden | high_high | missing | unknown | 67.98-108.99 (3) | 29.97 | ORS unavailable |
| R07 | Hamburg -> München | high_high | 776.6 | long | 23.99-75.98 (3) | 45.98 |  |
| R08 | Nürnberg -> Hamburg | high_high | 634.0 | long | 72.98-96.99 (3) | 32.98 |  |
| R09 | Hamburg -> Langenhagen | high_lower | 146.5 | short | 38.99-46.99 (3) | not obtained | past_travel_date |
| R10 | Frankfurt am Main -> Ratingen | high_lower | missing | unknown | 39.99-40.99 (2) | not obtained | past_travel_date; ORS unavailable |
| R11 | Dresden -> Görlitz | high_lower | 108.5 | short | 23.10-33.79 (3) | 7.98 | older_snapshot; regional/other services present |
| R12 | Nürnberg -> Dachau | high_lower | 154.1 | short | not obtained | not obtained |  |
| R13 | Düsseldorf -> Esslingen am Neckar | high_lower | 412.6 | medium | not obtained | not obtained |  |
| R14 | Berlin -> Tübingen | high_lower | 689.9 | long | 78.98-88.99 (3) | 39.47 | older_snapshot |
| R15 | München -> Rosenheim | high_lower | 70.9 | <100 control | 6.99-32.00 (3) | not obtained | older_snapshot; regional/other services present |
| R16 | Stuttgart -> Ludwigsburg | high_lower | 38.8 | <100 control | 27.00-27.00 (3) | not obtained | older_snapshot; regional/other services present |
| R17 | Esslingen am Neckar -> Cottbus | lower_lower | 651.4 | long | not obtained | not obtained |  |
| R18 | Rosenheim -> Kehl | lower_lower | 433.9 | medium | not obtained | not obtained |  |
| R19 | Ratingen -> Langenhagen | lower_lower | 283.8 | medium | not obtained | not obtained |  |
| R20 | Dachau -> Görlitz | lower_lower | 555.3 | long | not obtained | not obtained |  |

## Interpretation limits

No prediction accuracy or model coefficients are estimated here. The public-page sample
does not verify one-adult second-class ticket conditions, coach departure dates or
representative departure selection. Missing pages are not zero fares or proof of no service.
See README.md for the protocol and findings.md for observations and next steps.
