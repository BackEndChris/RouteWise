# German fare evidence panel

Initial retrieval day: **22 October 2026**, Europe/Berlin. This is documentation
research. It does not change RouteWise's fare model, scrape websites, issue
bookings or add a live rail/coach integration.

## Questions fixed before analysis

1. Do published fares vary with distance in the same way across routes?
2. How much do offers for different departures on the same route differ?
3. What information is missing when comparing major and smaller destinations?
4. Can repeated public-page checks support genuine price-change observations?

We do not claim that the displayed fares are representative market averages.

## Choosing 10 high-volume and 10 lower-volume destinations

The sampling frame is the **100-city overnight-stays table**, printed page 4
(PDF page index 3), in [Schollen's 2025 report](https://schollen-hotelberatung.de/wp-content/uploads/2025/09/Top100-Staedte-und-Ferienstandorte-2025.pdf).
It uses 2024 accommodation statistics. We select ranks 1-10 and 91-100 from
that same table; `cities.csv` records ranks and the reference year.

High group: Berlin, Munich, Hamburg, Frankfurt am Main, Cologne, Dusseldorf,
Stuttgart, Dresden, Nuremberg and Leipzig.

Lower group: Langenhagen, Ratingen, Gorlitz, Rosenheim, Ludwigsburg, Dachau,
Esslingen am Neckar, Kehl, Cottbus and Tubingen.

**These are not Germany's ten least busy places.** They are the lower ten of
this published 100-city frame. Overnight stays measure accommodation activity,
not train/coach passenger counts, commuter travel, seat occupancy or route demand.
The frame excludes many small places and holiday destinations classified
separately. Its data age and classification are limitations, not hidden facts.
The groups are exploratory sampling labels, not inputs to the fare estimator.

## Fixed route panel

`routes.csv` fixes 20 directional origin/destination pairs across all 20 cities:
8 high-high, 8 high-lower and 4 lower-lower. We deliberately include short,
medium and long journeys, plus two below-model-distance controls.
Classification uses the actual ORS result, not the intended distance at selection:

- below 100 km: out-of-scope control;
- 100 to less than 250 km: short;
- 250 to less than 500 km: medium;
- 500-800 km: long;
- above 800 km: outside the current model;
- missing distance: unclassified, never replaced by a guessed distance.

Not every group has equal counts in every distance band. This is a contrast
panel, not a random or representative sample of German journeys. Direction
matters; a return-direction fare is not substituted for a missing observation.
Links in the manifest are candidate public-page locations. The attempts log
records whether each location was actually accessible and route-specific.

## What was observed

- `observations/YYYY-MM-DD.csv`: normalized factual amounts from public pages.
- `attempts/YYYY-MM-DD.csv`: every planned route/mode check, including failures.
- `distances.csv`: successful official ORS road distances and safe failure codes.
- `locations.json`: the coordinates/country codes used by those distance queries.
- `findings.md`: initial interpretation and recommended modelling precautions.
- `summary.md`: reproducible route-level table, generated offline.

DB amounts come from the displayed example-departure table, including the actual
date, time, duration, transfers and service labels. They remain **displayed
"from" amounts**, not checkout-confirmed prices. Duplicate example rows on the
same page are collapsed. Train type is classified broadly from displayed service
codes; this does not verify ticket validity or the complete operating itinerary.

FlixBus values come from the route page's headline starting amount. They have
**no associated travel date or departure time**. They are undated promotional
minima. We do not equate them with the DB departure samples or call them typical.
FAQ values, if different, are noted as an inconsistency rather than averaged.

Neither page template clearly confirms the passenger count, fare class or full
ticket conditions for these displayed amounts. Those fields remain unverified.
Do not silently treat them as verified one-adult second-class observations.
No recorded row has been verified at checkout.

### Dates and freshness

`retrieved_on` is the actual research day. `batch_recorded_at_utc` is the time
the normalized batch was written, **not a per-page fetch timestamp**.
`page_snapshot` records DB's own "Stand" timestamp if present.
`crawl_description` preserves the browsing tool's relative crawl-age description;
it is not an exact source-update timestamp. Travel date is a third, separate date.

From 23 October, records also include an enclosing `retrieval_window_start_utc`
(the automation run start, not an individual fetch time), explicit currency,
`comparison_to_previous_day` and `repeat_of_observation_id`. A repeated display
links to its earlier row. A changed departure set is not a matched-ticket price
change; an undated headline change is not a dated fare change. Older rows retain
their original schema and are not rewritten to manufacture metadata.

Rows with travel dates before retrieval are `past_travel_date`; they are retained
as historical evidence, not current offers. On the initial day, a snapshot earlier
than 20 October is marked `older_snapshot`. Newer future-travel displays are
`future_travel_display`; that label **does not guarantee live freshness**.
Coach rows remain `undated_price` regardless of when the page was retrieved.

Future checks should use the same two-day snapshot-age convention relative to
their own retrieval day. They must not claim old or cached prices became newly
observed live quotes merely because a tool was called again.

## Missingness rules

`page_unavailable` means the tool could not retrieve the candidate page, which
may reflect a missing page, blocked access or a browser/cache limitation. It is
**not proof of no service**. A redirect to a general page is recorded separately.
Missing fares are blank, not zero. Missing routes stay in the attempt denominator.
From 24 October, an explicit HTTP 403 is recorded as `page_blocked`, with
`http_status=403`, rather than folded into a generic missing-page status. It
does not establish that a transport service or ticket is unavailable.
Follow-up exploratory searches may find better sources, but must be recorded as
supplemental observations with the actual direction and source; do not silently
replace a planned missing route with an easier city pair.

## ORS road distances and geocoding caution

The initial official ORS collection geocoded each city once, then requested the
20 routes, reusing coordinates. It made no Ignav or Tankerkonig requests.
17 distances succeeded; 3 Frankfurt-related routes returned HTTP errors.
The recorded Frankfurt coordinate is near the airport; its suitability is
unverified, and we have not established that this caused the routing errors.
Other city coordinates may also differ substantially from railway stations.

Distances are **between those exact recorded coordinates**, not standardized
city-centre, station-to-station, rail or coach route lengths. This is another
measurement uncertainty. Do not substitute FlixBus's route distance as an ORS
distance, or silently move endpoints to make a failed request succeed.
Any future correction needs a new anchor definition/version and an audit note.

To explicitly collect only missing distances:

```powershell
python docs/fare-study/collect_distances.py --fetch
```

This spends official ORS quota. It caches successes and prints no keys or raw
credential-bearing failures. **The scheduled observation days should reuse the
saved distances, not run this collector.** Map/routing attribution:
[openrouteservice / HeiGIT](https://openrouteservice.org/), map data ©
[OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

## Repeated observation days

A thread follow-up is scheduled for 10:00 Europe/Berlin on 23, 24 and 25 October
2026. It should append one batch on each actual day and then pause. These future
observations are **pending**, not already collected; the local app/host needs to
be available to execute them. Missed dates must remain missed.

Progress: all three follow-up batches (23, 24 and 25 October) are recorded.
The scheduled collection is complete; no missed days were invented. The final
batch ran in the evening of 25 October, rather than at the planned morning time.
These are distinct retrieval dates, not checks at a controlled time of day.
The completed follow-up automation has been deleted; further research would
require a new request.

The final batch also uses `newly_retrieved_after_missing` when a page yields
fares after the previous day's failed check. This is an access change, not
evidence that a fare or service newly appeared.

For each check, revisit the manifest's public links using browsing, never private
APIs or scraping. Record new attempt and observation files without overwriting
earlier batches. If the result is unchanged, preserve its source dates and label
it repeated evidence rather than an independent fresh quote. Update findings
only when the evidence supports a new observation. A failed page may be revisited
once per new day; do not hammer blocked endpoints or generate large URL grids.

Different **travel dates** on a rolling DB page are not a controlled time series.
Only compare a fare over time when origin, destination, departure date/time,
service, party and fare conditions actually match. Without those matches we can
describe page changes, not isolate demand, booking lead time or price volatility.
If controlled dates cannot be selected using the public interface, state the gap.

## Reproduce the documentation summary

```powershell
python docs/fare-study/summarize.py
```

This reads local CSVs only. It checks identifiers/dates, prints coverage counts
and writes `summary.md`. No new dependencies, provider calls or model fitting.
The first checkpoint intentionally leaves the application estimator unchanged.
