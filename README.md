# RouteWise: travel cost comparison

A Python/FastAPI portfolio project comparing one-way flight quotes, driving fuel
costs and educated train/coach fare guesses. Users can select a vehicle consumption
preset and automatically look up current German station prices, or enter their own
consumption and fuel price. Modelled ticket prices are planning estimates, not
confirmed services or bookable offers.

**Status: unfinished and no longer actively developed.** The checkpoint described
below is its final state. The original goal was to compare German rail fares with
flights and driving costs. Suitable live rail fare data was not available during
development, so train and coach prices are modelled estimates built from a small
fare study, not live quotes. This repository is meant to be cloned and run locally;
it is not hosted. See [Known limitations](#known-limitations) and
[Development history](#development-history). Quick start:
[Run locally](#run-locally-powershell-python-313); to run the tests without any
API keys, see [Tests](#tests).

Fare-model evidence: the documentation-only [20-destination German fare panel](docs/fare-study/README.md)
contains a route manifest, dated observations, missing/stale-source flags and
[initial findings](docs/fare-study/findings.md). The study does not change live estimates.

## Current checkpoint

- ORS geocoding and driving directions, preserving `GET /driving-route`.
- Ignav flight search for the requested adult group and German pricing market.
- `POST /compare` with individual query inputs: concurrent requests, normalized options, EUR cost ranking,
  itemized estimates, and graceful partial provider failures.
- Decimal arithmetic for money and mocked HTTP integration tests.
- Tankerkönig prices, car/passenger-van consumption presets, optional manual overrides,
  station attribution, a small in-memory cache and a shared fuel-lookup cooldown.
- Distance-based train/coach fare estimates, scenario ranges, explicit disclaimers
  and documented research/assumptions, sharing the existing ORS lookup.

This checkpoint includes a small HTML comparison page and the backend API.
PostgreSQL, Redis, Docker and deployment are not implemented yet. Actual train/coach
timetables, availability and live fares are not integrated.

## Run locally (PowerShell, Python 3.13)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```

Set `ORS_API_KEY`, `IGNAV_API_KEY` and `TANKER_API_KEY` in your local `.env`, then start.
Each provider needs its own account and key:

| Variable | Provider | Used for |
| --- | --- | --- |
| `ORS_API_KEY` | [openrouteservice](https://openrouteservice.org/) | Geocoding and driving routes (also the distance basis for train/coach estimates) |
| `IGNAV_API_KEY` | [Ignav](https://ignav.com/docs/one-way) | One-way flight quotes |
| `TANKER_API_KEY` | [Tankerkönig](https://creativecommons.tankerkoenig.de/) | Automatic German fuel prices (optional: enter a manual price instead) |

The application starts without keys, but the provider calls return safe error
messages until they are set. The test suite does not need keys.

```powershell
python -m uvicorn main:app --reload
```

Open **http://127.0.0.1:8000/app** for the comparison page. It uses Jinja2 templates,
Bootstrap CSS and an ordinary form submission/page reload. No frontend build or
JavaScript framework is needed. Read [the frontend guide](docs/frontend-guide.md)
to follow a request through the new files. The JSON health check remains at `/`.

For Swagger, open http://127.0.0.1:8000/docs. Expand `POST /compare` and click **Try it out**.
Each input has its own field, just like `/driving-route`; no JSON editing is needed.
Use these example values, replacing the date with a supported future departure date:

| Query field | Example |
| --- | --- |
| `start` | Berlin, Germany |
| `end` | Düsseldorf, Germany |
| `origin_airport` | BER |
| `destination_airport` | DUS |
| `departure_date` | 2026-11-20 |
| `passengers` | 2 |
| `vehicle_type` | car (dropdown: car or van) |
| `fuel_type` | e10 (dropdown: e5, e10 or diesel) |
| `consumption_l_per_100km` | Leave blank for the preset; optionally enter 6.5 |
| `fuel_price_per_liter` | Leave blank for automatic lookup; optionally enter 1.80 |
| `include_ground_estimates` | true (default); false keeps only driving/flights |

The method remains POST, but inputs are query parameters rather than a JSON body.
For an HTTP client, send `POST /compare?start=...&end=...` with all required query
parameters. With HTTPX, use `client.post("/compare", params=search_parameters)`.

Only one-way economy journeys for 1–5 adults sharing one suitable vehicle are
supported. Exact three-letter airport codes are explicit inputs; airport selection
is not inferred from city names. The user is responsible for choosing airports
that serve the intended locations. Dates are checked against today's UTC date.
Input strings are trimmed and airport codes are uppercased.

Both `/compare` and `/driving-route` support the vehicle/fuel dropdowns and optional
overrides. The default is a car using E10. Consumption presets are **7 L/100 km for
a car** and **10 L/100 km for a passenger van**, for all supported fuel types. They
are configurable product assumptions, not manufacturer specifications or measured
fleet averages. Enter your known consumption to override the preset. The current
five-passenger limit remains in place even for a van; vehicle capacity is not inferred.

## Automatic and manual fuel prices

Leave `fuel_price_per_liter` blank to use the nearest open station with the selected
fuel within 5 km of the geocoded driving origin. The query-field descriptions make
this selection rule explicit. Automatic coverage is Germany. The origin's existing
ORS coordinates are reused; no extra geocoding request is made. A single station
search retrieves all three fuel types, allowing subsequent fuel-type changes to
reuse those results.

`fuel_price` in the driving result reports the actual `price_per_liter`, source,
station name/address/distance, retrieval time, cache indicator and attribution.
The retrieval time is when RouteWise fetched the data, not the station's last
price-change time. Station prices keep their precision (typically three decimal
places); only final journey costs are rounded to cents. `consumption_source` and
`consumption_l_per_100km` show whether the calculation used a preset or an override.

Entering a manual fuel price bypasses Tankerkönig entirely, including its key
requirement and cooldown. Consumption and price overrides work independently.
An unavailable fuel API or missing station price never becomes a guessed price:
the comparison keeps usable flights and train/coach estimates and reports a `tankerkoenig` issue. Enter a
manual price to obtain a driving estimate in that case. The standalone driving
endpoint returns `503` when its automatic fuel lookup cannot supply a price.

The free API documents a one-request-per-minute limit. RouteWise uses an async
lock and a 60-second cooldown shared by both endpoints, plus an on-demand
five-minute cache bounded to 32 origins. Identical concurrent lookups share a
result. A new origin during the cooldown returns an issue with the remaining wait
instead of sending another request. Failed attempts also consume the cooldown;
fuel requests are not retried. There is no polling or persistent price archive.
Run a **single application worker** with this in-memory gate. Restarts clear it;
multiple workers/instances would need a shared gate before public deployment.

## Train and coach fare guesses

By default, `/compare` adds these options for journeys with **both endpoints
identified as German by ORS**, covering **100-800 road km**:

```text
Coach central fare per adult = EUR 5 + EUR 0.06 x ORS road km
Train central fare per adult = EUR 10 + EUR 0.12 x ORS road km
```

Coach scenarios are 0.65-1.80 times the central value; train scenarios are
0.50-1.80 times it. Adult fares are rounded to cents before multiplying by the
passenger count. At 560 km, coach is EUR 38.60 per adult (EUR 25.09-69.48 scenarios),
and train is EUR 77.20 (EUR 38.60-138.96 scenarios).

These are provisional model parameters informed by a small public sample, **not
measured averages or statistically validated predictions**. Supply and demand,
booking lead time, departure time, holidays and other factors affect real fares;
actual prices may fall outside the range. The travel date does not adjust the
model. Group discounts, passes, discount cards, station access, reservations and
optional extras are not modelled. The train option estimates an intercity ticket,
not the cheapest regional/day-ticket combination.

Each option includes `price_basis=distance_estimate`, a `model_version`,
`estimated_per_person_range`, `estimated_total_range`, `distance_basis` and
`service_availability=not_checked`, plus the disclaimers in `assumptions`.
Road distance is a proxy for transport distance; no operator, departure, transfer
count or duration is invented. Duration stays `null`. Both German endpoints do
not guarantee that an actual journey stays inside Germany.

Set `include_ground_estimates=false` to exclude these guesses. Unknown geography
or an unsupported distance produces an explanatory `ground_estimates` issue
without removing usable driving/flights. Fuel failures still allow train/coach
estimates; an ORS failure prevents all three distance-based modes.

See [fare research and model rationale](docs/fare-estimates.md) for dated source
links, real ORS sample distances, limitations and the exact parameter choices.
RouteWise does not scrape fare websites or call train/coach APIs at runtime.

## Comparison rules

```text
Driving fuel cost = distance_km / 100 × consumption_l_per_100km × fuel_price_per_liter
Flight estimate  = quoted group ticket amount
Cost per person  = estimated total / passengers
```

The adapter sends `adults=passengers`, uses the returned itinerary amount as the
group quote, and does not multiply it again. The API's exact quote and baggage
semantics must still be checked against representative live booking flows.

Options are sorted by estimated **total group cost**. All money is EUR; no exchange
conversion is performed. `ranking_note` explains that mixing point estimates and
quotes does not identify the cheapest available ticket; overlapping ranges remain
uncertain. `price_basis` distinguishes `provider_quote`, `fuel_estimate` and
`distance_estimate`. Unknown, malformed, non-EUR, unverified, zero-price,
wrong-airport and explicitly self-transfer flight results are excluded, with an
issue reporting the count. Other usable flights remain available.

Money is rounded half up to cents and serialized as JSON **strings**, such as
`"65.52"`, to preserve decimal precision. The original driving endpoint now also
uses this representation and adds currency, breakdown and assumption fields.

Driving duration comes from ORS and rounds up to whole minutes. Flight duration
is the provider's elapsed flight/layover duration, without airport transport or
check-in/security waiting time. If elapsed flight time is missing, duration stays
`null`; missing baggage allowance also stays `null` rather than becoming zero.

Costs are estimates, not guaranteed checkout prices or a complete ownership-cost
comparison. Tolls, parking, wear, driving breaks, airport transport and unquoted
flight extras are excluded. Fuel price is either user-entered or a recent station
observation; neither is a forecast for the departure date.
Flight `observed_at` is retained when supplied; it is not a guarantee of freshness.
Even with the self-transfer filter, a protected through-ticket is not guaranteed.

## Failure behavior

- `200`: at least one usable option, with any issues listed in `issues`.
- `partial=true`: a provider failed, an estimate was outside its scope, results were excluded, or no usable flights
  were found. Always inspect issues before treating a result as a full comparison.
- `503`: no usable options; the same response structure explains why.
- `422`: invalid request, rejected before external calls.

Missing credentials, timeouts, HTTP errors, invalid JSON and malformed provider
data produce safe messages without upstream URLs, response bodies or keys.
Unexpected programming errors are not silently converted into provider outages.
The standalone driving endpoint uses `404` for unknown locations/no route and
`503` for provider failures.

## Architecture

```text
main.py                  Thin HTTP routes and shared async HTTP client lifecycle
models.py                Request validation and normalized response models
services/comparison.py   Concurrent orchestration, partial failure handling, ranking
services/driving.py      Fuel calculation and per-person costs
services/flights.py      Flight ticket totals, per-person costs and assumptions
services/ground_estimates.py Train/coach pricing scenarios and scope checks
services/costs.py        Shared monetary rounding
providers/ors.py         ORS requests and route normalization
providers/ignav.py       Ignav requests and itinerary normalization
providers/tankerkoenig.py Station lookup, normalization, cache and request gate
providers/http.py        Shared HTTP/JSON error handling
providers/errors.py      Framework-independent provider errors
tests/                   Mocked provider responses and API/business behavior
```

Ground calculations and flight search run concurrently using `asyncio.gather`.
ORS's two geocoding requests and route lookup run sequentially within the ground
task. Driving and both fare models reuse that one normalized route. A shared `AsyncClient`
reuses HTTP connections and is closed on application shutdown. Each ORS GET can
retry once after a connection/read timeout, with a short delay. Persistent timeout
messages identify origin geocoding, destination geocoding or directions. Flight
POSTs, rate limits and pool exhaustion are not automatically retried. Fuel lookup
runs after the route lookup when no manual price is supplied, while flight search
can continue concurrently. There is no background polling or database.

## Tests

```powershell
python -m pytest -q
```

Tests replace the HTTP transport and credentials. They do not spend API credits
or use your real keys. Coverage includes group totals, currency/status filtering,
missing optional data, cost ranking, concurrent provider startup, validation,
provider outages, missing keys, error-message redaction and the driving endpoint.
Fuel tests additionally cover presets, independent overrides, nearest-open station
selection, source metadata, missing prices, cooldowns, concurrent lookups and cache expiry.
Ground estimate tests cover scenario/group arithmetic, supported geography and
distance boundaries, default inclusion and opt-out, safe partial failures,
unchanged HTTP request counts, disclaimers and the four-mode OpenAPI response.

Passing mocked tests does not establish live coverage, fare accuracy, service
availability or upstream data licensing. Ignav data provenance remains unverified;
do not describe it as an established direct airline integration. Public deployment
also needs request limiting and a spending cap to protect API quotas.

Historical note: before the query-input revision, one live BER → DUS comparison for two adults
returned HTTP 200, one driving option and ten flight options, with no provider
issues. This confirms provider compatibility for that search, not universal route
coverage or checkout-price accuracy. The query interface and simplified ticket-only
comparison are tested with mocked provider responses. The installed
Starlette test client emits an httpx deprecation warning; tests still pass.

Fuel checkpoint verification (historical; the suite has grown since): the mocked tests passed. Live automatic van/E10 and
car/diesel driving estimates both returned HTTP 200 with station metadata. The
second lookup reused cached station data, so only one Tankerkönig request was needed.

## Provider references and attribution

- [openrouteservice](https://openrouteservice.org/) by HeiGIT;
  map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
- [ORS restrictions](https://openrouteservice.org/restrictions/).
- [Ignav one-way documentation](https://ignav.com/docs/one-way),
  [response format](https://ignav.com/docs/response-format), and
  [public schema](https://ignav.com/api/openapi.json).
- [Tankerkönig API documentation](https://creativecommons.tankerkoenig.de/):
  fuel prices from [Tankerkönig](https://www.tankerkoenig.de), MTS-K data, CC BY 4.0.
  Attribution is also included in automatic fuel-price responses.

Keys belong only in environment variables. `.env` is ignored; `.env.example`
contains placeholders. Never share live HTTP exception traces containing
credential-bearing URLs or commit real provider response captures without review.

## Known limitations

- **Rail fares are modelled:** suitable live rail fare data was not available during
  development. Train and coach prices are distance-based estimates with wide scenario
  ranges (see [fare research and model rationale](docs/fare-estimates.md)); no timetable,
  availability or live fare is integrated.
- **Flight data provenance is unverified:** do not describe the Ignav integration as an
  established direct airline integration.
- **No Docker, database, CI test pipeline or deployment setup.** PostgreSQL and Redis
  are not used. The fuel-price cache and cooldown are in memory, so run a single
  application worker.
- **No per-client rate limiting or spending cap.** Each comparison calls paid or quota-limited
  providers. Only the Tankerkönig fuel lookup has a shared cooldown, so the application
  is not suitable for public hosting as it stands.
- **Provider keys travel as URL query parameters** for ORS and Tankerkönig; avoid logging
  full request URLs (for example by enabling httpx INFO logging) and never share traces
  that contain them.
- The comparison page loads Bootstrap from a CDN, so it needs internet access.

## Dependency audit

Dependencies are pinned in `requirements.txt`. To check them against known
vulnerabilities (the same command runs weekly in
`.github/workflows/dependency-audit.yml`):

```powershell
python -m pip install pip-audit
python -m pip_audit -r requirements.txt
```

## Development history

| Date | Commit | Milestone |
| --- | --- | --- |
| 2026-10-19 | `738c6f4` | Initial driving comparison flow |
| 2026-10-19 | `b587e39` | Ignore Python cache files |
| 2026-10-20 | `f3df2f2` | Normalized driving travel option |
| 2026-10-20 | `95e426a` | Flight and driving comparison with async providers and tests |
| 2026-10-20 | `7297594` | Automatic fuel pricing, plus train and coach fare estimates |
| 2026-10-20 | `04eb000` | Server-rendered comparison page with Jinja2 and Bootstrap |
| 2026-12-09 | `971398a` | Added the 20-destination German fare study (dated observations, route manifest, findings) |

The fare study under `docs/fare-study/` records the research behind the train/coach
model, including the daily collection attempts and the missing or stale-source flags.
