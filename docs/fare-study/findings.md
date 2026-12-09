# Initial findings — 22 October 2026

## Status

This is the **first observation day**, not a completed multi-day study.
The fixed panel covers 20 destinations and 20 directional routes. We attempted
both modes on every route: 40 route/mode checks. Public pages yielded 40 unique
rail example rows from 14 route pages and 10 coach headline prices. Sixteen
route/mode checks did not yield a route-specific fare, including one redirect.
Seventeen ORS distances succeeded; the three Frankfurt-related routes failed.
See `summary.md` and the CSVs for the full panel, including missing cells.

No estimator coefficients have changed. No market accuracy claim is justified.

## 1. Price depends on departure and product, not just distance

On [Munich-Stuttgart](https://www.bahn.de/reisen/view/verbindung/muenchen/stuttgart.shtml),
the same DB snapshot displayed EUR 19.98, 32.99 and 47.99 for ICE departures on
29 October. The highest displayed amount is about 2.4 times the lowest despite
the endpoints being identical. This is not a time-series price change: the
departures themselves differ, and full fare conditions are not verified.

The [Cologne-Frankfurt page](https://www.bahn.de/reisen/view/verbindung/koeln/frankfurt.shtml)
showed EUR 29.99-77.69 for three departures with different service combinations
and transfer counts. One cheap departure is at 23:55. A model of the cheapest
any-time offer would describe a different product than convenient daytime travel.

**Modelling implication:** a distance baseline may be a useful scale, but a
single price must not be sold as a typical date/time-specific offer. Add a
departure window and product category to any future controlled dataset.

## 2. Regional and long-distance fares need separate treatment

The [Leipzig-Dresden page](https://www.bahn.de/reisen/view/verbindung/leipzig/dresden.shtml)
mixed an ICE example and regional examples. On
[Munich-Rosenheim](https://www.bahn.de/reisen/view/verbindung/muenchen/rosenheim.shtml),
the page displayed EUR 6.99/9.99 for RJX/RJ examples and EUR 32.00 for a BRB
example with a transfer. Those rows must not be pooled as homogeneous ICE fares.

The two below-100-km controls are Munich-Rosenheim and Stuttgart-Ludwigsburg.
The latter page displayed EUR 27.00 repeatedly for short regional journeys.
We have not verified the ticket product/party behind those amounts. That is a
reason to investigate the display semantics, not evidence that an ordinary
single-adult local ticket costs EUR 27.00.

**Modelling implication:** keep the current 100-km lower scope boundary until
we can distinguish local/regional tickets, intercity admissions, passes and
group products. Do not fit a universal rail per-km rate to mixed ticket types.

## 3. Coach starting fares show a distance scale, not typical prices

The sampled high-high coach headlines included Leipzig-Dresden EUR 8.48,
Munich-Stuttgart EUR 12.98, Hamburg-Berlin EUR 12.98, Nuremberg-Hamburg EUR 36.47
and Hamburg-Munich EUR 45.98. The endpoints and ORS distances broadly support
the intuition that longer trips may have higher advertised minima.

However, the sample is small and selected, those fares have no travel date,
and a longer journey need not have the higher fare. These amounts do not tell
us what a traveller pays on a chosen day. Do not treat the source's own route
distance as interchangeable with our ORS road distance.

**Modelling implication:** retain coach minima as a separate evidence category.
They might inform a cheap-advance scenario after stronger verification; they
cannot establish the central estimate or a statistical uncertainty interval.

## 4. The lower group has a major evidence-availability problem

The panel deliberately includes every planned low-low pair even when neither
public page could be obtained. Missingness is part of the result, not a reason
to delete that route from the sample. Access failure can mean nonexistent SEO
pages, blocked retrieval or missing cached content; it does not establish that
a train/coach service is absent.

Several lower-ranked places are near major cities: e.g. Dachau near Munich,
Ludwigsburg/Esslingen near Stuttgart, and Ratingen near Dusseldorf. Langenhagen
also has airport-related travel. Overnight-stay rank therefore cannot be
interpreted as independent route demand or transport isolation.

**Modelling implication:** do not add a "quiet destination" surcharge/discount.
Availability and local access may matter more than city popularity, and the
current evidence cannot separate these effects from geography and product type.

## 5. Some apparently current pages contain historical travel examples

The [Hamburg-Langenhagen page](https://www.bahn.de/reisen/view/verbindung/hamburg/langenhagen.shtml)
showed departures on 14 October, and
[Frankfurt-Ratingen](https://www.bahn.de/reisen/view/verbindung/frankfurt/ratingen.shtml)
showed 20 September. Both travel dates precede this research day. Across the
rail rows, five are past-travel examples; twelve more use snapshots older than
the initial two-day freshness convention. Even a page described as crawled
"today" is not proof that the fares or travel dates are current.

**Modelling implication:** record retrieval, source snapshot and departure dates
separately. Do not train a booking-lead-time model on retrieval date when the
source actually generated the offer weeks earlier.

## 6. Repeated page checks do not automatically measure volatility

Follow-ups on 23-25 October are scheduled, but remain pending. A changed fare
on a changed travel date/time is not evidence that the same ticket became
more expensive. Unchanged cached content is repeated evidence, not a fresh quote.
Controlled comparisons require matching route, travel date/time, product,
passenger count, class and conditions. Public snippets may not provide all that.

## 7. Fare units and geography require verification before fitting

These page excerpts do not explicitly establish party count or complete fare
conditions. All rows retain an unverified-party/class flag. We have not checked
checkout. Thus we cannot call the displayed amounts verified one-adult fares or
claim a model's per-adult euro error against them.

City geocoding is another uncertainty: some ORS points are near airports rather
than main stations. The exact recorded coordinates make the distances
reproducible, but not necessarily comparable to train/coach terminal distances.
The Frankfurt routing failures are retained, not filled with guesses.

## Recommended next decision

Keep the current model explicitly provisional. The most promising improvements
to investigate are separate regional/intercity product treatment and booking
lead time/departure window, **after** acquiring comparable dated observations.
This first batch supports those research questions; it does not estimate their
coefficients or demonstrate that a more complex model predicts better.

Before any fit: verify the one-adult fare basis on a small subset using the
public booking interface; preserve missing routes; separate promo minima;
standardize geographic anchors; and hold out entire routes and observation
days for evaluation. The multi-day follow-ups may expose freshness problems
more clearly even if they cannot deliver controlled live-price observations.

## Follow-up — 23 October 2026

The second actual retrieval day checked the same 40 route/mode cells, reusing
saved distances and making no ORS/flight/fuel API requests. Coverage remained
14 rail pages with 40 deduplicated fare rows, 10 coach headline prices, and
16 checks without a route-specific fare. The new dated CSVs preserve every
attempt; the 22 October files are unchanged.

Of today's 50 fare displays, **37 repeat the previous day's exact observed
departure/amount details**. They are explicitly linked to earlier observation
IDs and must not be treated as 37 independent new quotes. Source snapshot dates
are preserved, including historical September/October examples. An age-status
change caused by one day elapsing is not a fare change.

### One changed coach headline

The [Hamburg-Berlin page](https://www.flixbus.de/busverbindung/fernbus-hamburg-berlin)
now displayed EUR 12.48, versus EUR 12.98 in the previous batch. This is a
EUR 0.50 decrease in the **undated advertised starting amount**. No travel date
or departure is attached, so it does not measure a particular ticket becoming
cheaper and does not support a daily demand multiplier. The other nine coach
headlines repeated their earlier amounts.

### Four rail pages changed their departure sets

- Cologne-Frankfurt: examples moved from 29 to 30 October; displayed amounts
  now EUR 47.99-61.99, versus EUR 29.99-77.69 for yesterday's different set.
- Dusseldorf-Leipzig: examples moved from 28 October to 4 November, with the
  source snapshot advancing from 14 to 21 October; amounts now EUR 56.99-89.99.
- Hamburg-Munich: examples moved from 28 to 30 October; displayed amounts now
  EUR 55.99-118.99, versus EUR 71.98-96.99 previously.
- Nuremberg-Hamburg: examples moved from 27 to 29 October; amounts now
  EUR 63.99-73.98, versus EUR 63.99-75.98 previously.

These twelve rows are tagged `different_departure_set`, not price changes for
matched tickets. Even when clock time is unchanged, the travel date differs.
The other ten rail pages repeated their prior sample details.

Sources: [Cologne-Frankfurt](https://www.bahn.de/reisen/view/verbindung/koeln/frankfurt.shtml),
[Dusseldorf-Leipzig](https://www.bahn.de/reisen/view/verbindung/duesseldorf/leipzig.shtml),
[Hamburg-Munich](https://www.bahn.de/reisen/view/verbindung/hamburg/muenchen.shtml),
[Nuremberg-Hamburg](https://www.bahn.de/reisen/view/verbindung/nuernberg/hamburg.shtml).

### What this adds to the estimation research

Repeated checks are successfully exposing **rolling-example selection and stale
content**, rather than yielding a controlled live-fare time series. Comparing
daily minima/means without matching travel dates would confound departure
selection with price movement. This strengthens the requirement to retain
travel dates, snapshot dates and repeat IDs before any model calibration.
It does not establish a weekday/weekend, booking-lead-time or popularity effect.
No fare-model parameters changed. The 24 and 25 October follow-ups are pending.

## Follow-up — 24 October 2026

The third actual retrieval day checked all 40 planned route/mode cells again.
Saved road distances were reused, with no ORS requests. Today yielded 37 unique
rail rows from 13 pages and 10 coach headline prices: 47 fare displays in total.
Seventeen route/mode cells did not yield a fare. The new access loss was the
Leipzig-Dresden DB page, which explicitly returned HTTP 403; its attempt is
`page_blocked` with `http_status=403`. Yesterday's fares were not carried forward
as today's observations. The other missing/redirect cells remain in the
denominator, without being interpreted as no service.

### Three changed coach headlines

| Direction | 23 October headline (EUR) | 24 October headline (EUR) |
| --- | ---: | ---: |
| Cologne-Frankfurt | 10.98 | 9.48 |
| Hamburg-Berlin | 12.48 | 11.98 |
| Nuremberg-Hamburg | 36.47 | 33.98 |

Sources: [Cologne-Frankfurt](https://www.flixbus.de/busverbindung/fernbus-koeln-frankfurt-main),
[Hamburg-Berlin](https://www.flixbus.de/busverbindung/fernbus-hamburg-berlin),
[Nuremberg-Hamburg](https://www.flixbus.de/busverbindung/fernbus-nuernberg-hamburg).

These are changes in undated promotional minima, not matched-ticket price
changes. Seven other coach headlines repeated. The displays do not establish
a weekend or demand effect, or fares for a particular intended travel date.

### Four rail pages changed their departure sets again

| Direction | Previous sample travel date | Current sample travel date | Current displayed range (EUR) |
| --- | --- | --- | ---: |
| Munich-Stuttgart | 2026-10-29 | 2026-10-30 | 19.98-51.99 |
| Hamburg-Berlin | 2026-10-29 | 2026-10-30 | 41.99-58.99 |
| Frankfurt-Dresden | 2026-10-28 | 2026-10-30 | 67.98-108.99 |
| Nuremberg-Hamburg | 2026-10-29 | 2026-10-30 | 41.99-99.99 |

Sources: [Munich-Stuttgart](https://www.bahn.de/reisen/view/verbindung/muenchen/stuttgart.shtml),
[Hamburg-Berlin](https://www.bahn.de/reisen/view/verbindung/hamburg/berlin.shtml),
[Frankfurt-Dresden](https://www.bahn.de/reisen/view/verbindung/frankfurt/dresden.shtml),
[Nuremberg-Hamburg](https://www.bahn.de/reisen/view/verbindung/nuernberg/hamburg.shtml).

Those eleven rows are tagged `different_departure_set`. Their pages display
23 October source snapshot dates, retained separately from today's retrieval
date. The other nine retrievable rail pages repeated prior sample details.
Across both modes, 33 of 47 rows repeat yesterday's evidence and link to the
previous observation IDs. The eleven different rail samples and three changed
coach headlines must not be presented as fourteen same-ticket price changes.

### Modelling implications

Access is not stable even for a major route. Training only on successful pages
would change the sample composition as pages become blocked or available.
Missing fares must not be replaced with zero or yesterday's fares.

The panel still mixes rolling departure examples, stale snapshots and undated
promotional minima, with passenger/class conditions and checkout availability
unverified. No controlled same-ticket price movement has been established.
No estimator parameters changed. The final 25 October follow-up remains pending.

## Final follow-up — 25 October 2026

All three requested follow-up days are now recorded, following the initial
22 October batch. Today's retrieval window began at 19:20 UTC (20:20 Berlin),
so the observations do not share a fixed morning retrieval time. All 40 fixed
route/mode cells were checked once; no additional routing requests were made.

The final batch contains 40 unique rail examples from 14 pages and nine coach
headline minima: 49 displays. Seventeen cells yielded no fare (16 unavailable
pages and one redirect). Of the 49 rows, 30 repeat yesterday's displays,
14 are from different rail departure sets, three are from a recovered page,
and two are changed undated coach headlines. Repeats retain their prior IDs.

### Access recovery and loss

The [Leipzig-Dresden DB page](https://www.bahn.de/reisen/view/verbindung/leipzig/dresden.shtml)
was retrievable after yesterday's HTTP 403. It displayed three examples for
1 November, from EUR 9.99 to EUR 23.10, with a 25 October source snapshot.
The rows are `newly_retrieved_after_missing`, not newly available services or
measured fare changes. Conversely, the
[Cologne-Frankfurt coach page](https://www.flixbus.de/busverbindung/fernbus-koeln-frankfurt-main)
returned an unspecified unexpected status today. No numeric HTTP status was
provided by the tool, so none is invented. Its prior EUR 9.48 headline is not
carried into today's observation file.

### Changed examples and headlines

Five already-retrievable rail pages rolled to other travel dates. Their
14 unique examples are not repeat measurements of the same tickets:

| Direction | 24 October sample travel date | 25 October sample travel date | Current displayed range (EUR) |
| --- | --- | --- | ---: |
| Cologne-Frankfurt | 2026-10-30 | 2026-10-31 | 28.94-47.99 |
| Munich-Stuttgart | 2026-10-30 | 2026-11-01 | 14.99-56.99 |
| Hamburg-Berlin | 2026-10-30 | 2026-11-01 | 22.99-54.99 |
| Hamburg-Munich | 2026-10-30 | 2026-10-31 | 23.99-75.98 |
| Nuremberg-Hamburg | 2026-10-30 | 2026-11-01 | 72.98-96.99 |

Sources: [Cologne-Frankfurt](https://www.bahn.de/reisen/view/verbindung/koeln/frankfurt.shtml),
[Munich-Stuttgart](https://www.bahn.de/reisen/view/verbindung/muenchen/stuttgart.shtml),
[Hamburg-Berlin](https://www.bahn.de/reisen/view/verbindung/hamburg/berlin.shtml),
[Hamburg-Munich](https://www.bahn.de/reisen/view/verbindung/hamburg/muenchen.shtml),
[Nuremberg-Hamburg](https://www.bahn.de/reisen/view/verbindung/nuernberg/hamburg.shtml).

The [Hamburg-Berlin coach headline](https://www.flixbus.de/busverbindung/fernbus-hamburg-berlin)
changed from EUR 11.98 to EUR 12.98; the
[Nuremberg-Hamburg headline](https://www.flixbus.de/busverbindung/fernbus-nuernberg-hamburg)
changed from EUR 33.98 to EUR 32.98. Seven other coach headlines repeated.
None has an associated departure date, and a headline change does not establish
a matched-ticket price change or an effect of demand.

### What the completed panel can support

Across four actual retrieval dates, the records contain 160 planned checks and
196 fare-display rows. This is not 196 independent live quotes: repeated
displays and rolling examples account for much of the total. Lower-group page
coverage remains limited, and overnight-stay ranks are not transport demand.

The useful outcome is an auditable account of the evidence and its limits:
distance alone misses departure/product differences; regional and intercity
examples should be separated; coach promotional floors should not be fitted
as typical dated fares; and inaccessible pages must remain explicit missing
data. Daily page changes cannot isolate booking lead time or demand while the
underlying travel dates, products and conditions are uncontrolled.

These observations do not justify replacing the current coefficients with
fitted market averages or advertising a prediction accuracy score. A defensible
next calibration dataset would need fixed future travel dates, departure windows,
verified party/class and fare conditions, and held-out routes, with repeat
snapshots deduplicated. This study makes that gap visible rather than filling it
with assumed data. No estimator code or parameters changed; no git commits were
made. The scheduled study is complete, and its follow-up automation has been
deleted so no further checks run.
