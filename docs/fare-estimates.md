# Train and coach estimate research

Reviewed 20 October 2026. This is a small exploratory sample, **not a representative
fare dataset, fitted predictor or evidence of what tickets "usually" cost**.
Public pages were read during development. RouteWise does not scrape them or make
requests to DB/FlixBus when serving comparisons. No new supplier API is needed.

An expanded, documentation-only [20-destination evidence panel](fare-study/README.md)
started on 22 October 2026. It preserves missing/stale observations and separates
promotional minima from dated departures. It has not changed these model coefficients.

## Published examples and ORS distances

Distances below came from live ORS driving-car requests for the named German
cities on the review date, using the existing geocoding/directions adapter.
They are road distances between geocoded city locations, not station-to-station
distances, rail distances or FlixBus route lengths.

| Journey | ORS road km | FlixBus advertised starting fare | DB displayed departure fares |
| --- | ---: | ---: | --- |
| Berlin-Hamburg | 287.9244 | EUR 15.48 | EUR 50.99, 78.98, 56.99; 27 October 2026 |
| Berlin-Munich | 585.5635 | EUR 27.98 | EUR 96.99, 103.99, 71.98; 26 October 2026 |
| Berlin-Dusseldorf | 570.2384 | EUR 28.47 | EUR 46.99 and 49.99; 27 October 2026 |

Each fare is the public page's displayed amount, **not checkout-verified**. FlixBus
amounts are undated promotional starting prices, not average or date-specific
quotes. Its Dusseldorf page also showed a different starting amount in the FAQ,
illustrating inconsistent page sections. DB displayed amounts are also labelled
"from" for particular departures; the Dusseldorf page repeated one departure,
which is not an independent observation. DB pages reported snapshots from
19-20 October. Prices may subsequently change.

Additional short-distance check: Frankfurt-Cologne advertised EUR 8.98 on FlixBus;
DB displayed EUR 33.99, 29.99 and 47.99 for 27 October. The live ORS lookup returned
an HTTP error, so no ORS distance or per-km rate is claimed for that example.

Sources:

- [FlixBus Berlin-Hamburg](https://www.flixbus.de/busverbindung/fernbus-berlin-hamburg)
- [FlixBus Berlin-Munich](https://www.flixbus.de/busverbindung/fernbus-berlin-muenchen)
- [FlixBus Berlin-Dusseldorf](https://www.flixbus.de/busverbindung/fernbus-berlin-duesseldorf)
- [DB Berlin-Hamburg](https://www.bahn.de/reisen/view/verbindung/berlin/hamburg.shtml)
- [DB Berlin-Munich](https://www.bahn.de/reisen/view/verbindung/berlin/muenchen.shtml)
- [DB Berlin-Dusseldorf](https://www.bahn.de/reisen/view/verbindung/berlin/duesseldorf.shtml)
- [FlixBus Frankfurt-Cologne](https://www.flixbus.de/busverbindung/fernbus-frankfurt-main-koeln)
- [DB Frankfurt-Cologne](https://www.bahn.de/reisen/view/verbindung/frankfurt/koeln.shtml)

## What this supports, and what it does not

The three coach starting fares are about EUR 0.048-0.054 per ORS road km.
This supports a rough distance scale for these advertised minima, not an average
market fare. Comparable-distance DB examples vary substantially: route and
departure matter, so distance cannot uniquely determine price. These examples
do not establish a statistical relationship or an accuracy claim.

We use deliberately transparent provisional assumptions:

| Mode | Central one-way adult fare | Lower scenario | Higher scenario |
| --- | --- | --- | --- |
| Coach | EUR 5 + EUR 0.06 x road km | central x 0.65 | central x 1.80 |
| Intercity train | EUR 10 + EUR 0.12 x road km | central x 0.50 | central x 1.80 |

The coach central assumption is above the sampled promotional minima to avoid
calling those minima normal prices. The rail assumption gives the broad scale of
the sample without using one route's fare as a universal tariff. **The bases,
rates and multipliers are engineering judgments, not fitted coefficients or
measured percentiles.** The broad scenarios happen to encompass the sampled
displayed fares; this is an in-sample sanity check, not validation on unseen data.
There are no unsupported booking-lead-time, weekend or holiday multipliers.

At 560 road km the per-adult coach central estimate is EUR 38.60, with scenarios
EUR 25.09-69.48. Train is EUR 77.20, with scenarios EUR 38.60-138.96. Actual fares
can fall outside either range. Per-adult amounts are rounded to cents, then
multiplied by the adult count so group and per-person amounts agree.

## Scope and presentation

Version: `de-distance-v1-2026-10-20`, defined in `services/ground_estimates.py`.
The 100-800 road-km scope is a conservative product boundary around intercity
travel, not a claim that the sample validates every journey in that interval.
Both geocoded endpoints must have ORS country code DE/DEU. Unknown/international
locations or distances outside the scope produce a comparison issue; other
usable modes remain. Routes with German endpoints are not guaranteed to stay
inside Germany. This model does not check the actual transport route at all.

Responses identify `price_basis=distance_estimate`, model version, scenario ranges,
road-distance basis and `service_availability=not_checked`. Duration is null.
No operator, service, transfer count or ticket availability is invented.
The model does not incorporate the chosen travel date, passes, BahnCards, group
discounts, station access, reservations or optional extras. It is not a regional
day-ticket model and makes no claim to find the cheapest train fare.

Each result carries the disclaimer that it is an educated guess, with supply,
demand, booking time and other factors affecting actual prices. The response's
ranking note explains that sorting point estimates alongside quotes does not
identify the cheapest available ticket. Overlapping ranges are not resolved by
the ranking. Users can disable these options with `include_ground_estimates=false`.

## Implementation and future calibration

One ORS route is shared by driving and both estimates. A fuel lookup failure
does not remove the train/coach estimates. An ORS failure prevents all three
distance-based modes, while flights can still succeed. Existing providers run
concurrently and no additional HTTP requests are introduced per comparison.

To improve accuracy, obtain permitted dated fare observations, separate training
and evaluation data by route/date, and report prediction error before using
"typical" or confidence claims. Change the model version when assumptions change.
Do not automatically collect fares through undocumented endpoints or scraping.
