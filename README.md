# RouteWise: fly or drive

A Python/FastAPI portfolio project comparing one-way flight quotes with estimated
driving fuel costs. Users supply fuel price and consumption for now; automatic
German fuel-price lookup is a later checkpoint pending Tankerkönig access.

## Current checkpoint

- ORS geocoding and driving directions, preserving `GET /driving-route`.
- Ignav flight search for the requested adult group and German pricing market.
- `POST /compare` with individual query inputs: concurrent requests, normalized options, EUR cost ranking,
  itemized estimates, and graceful partial provider failures.
- Decimal arithmetic for money and mocked HTTP integration tests.

This checkpoint is a backend API, usable through Swagger UI. A frontend, fuel-price
API, PostgreSQL, Redis, Docker and deployment are not implemented yet. Trains and
buses are outside the current scope.

## Run locally (PowerShell, Python 3.13)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```

Set `ORS_API_KEY` and `IGNAV_API_KEY` in your local `.env`, then start:

```powershell
python -m uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs. Expand `POST /compare` and click **Try it out**.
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
| `consumption_l_per_100km` | 6.5 |
| `fuel_price_per_liter` | 1.80 |

The method remains POST, but inputs are query parameters rather than a JSON body.
For an HTTP client, send `POST /compare?start=...&end=...` with all required query
parameters. With HTTPX, use `client.post("/compare", params=search_parameters)`.

Only one-way economy journeys for 1–5 adults sharing one suitable vehicle are
supported. Exact three-letter airport codes are explicit inputs; airport selection
is not inferred from city names. The user is responsible for choosing airports
that serve the intended locations. Dates are checked against today's UTC date.
Input strings are trimmed and airport codes are uppercased.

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
conversion is performed. Unknown, malformed, non-EUR, unverified, zero-price,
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
flight extras are excluded. Fuel price is user-entered and is not a forecast for the departure date.
Flight `observed_at` is retained when supplied; it is not a guarantee of freshness.
Even with the self-transfer filter, a protected through-ticket is not guaranteed.

## Failure behavior

- `200`: at least one usable option, with any issues listed in `issues`.
- `partial=true`: a provider failed, results were excluded, or no usable flights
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
services/costs.py        Shared monetary rounding
providers/ors.py         ORS requests and route normalization
providers/ignav.py       Ignav requests and itinerary normalization
providers/http.py        Shared HTTP/JSON error handling
providers/errors.py      Framework-independent provider errors
tests/                   Mocked provider responses and API/business behavior
```

Both modes run concurrently using `asyncio.gather`. ORS's two geocoding requests
and route lookup run sequentially within the driving task. A shared `AsyncClient`
reuses HTTP connections and is closed on application shutdown. Each ORS GET can
retry once after a connection/read timeout, with a short delay. Persistent timeout
messages identify origin geocoding, destination geocoding or directions. Flight
POSTs, rate limits and pool exhaustion are not automatically retried. There is no
background polling, database or caching at this checkpoint.

## Tests

```powershell
python -m pytest -q
```

Tests replace the HTTP transport and credentials. They do not spend API credits
or use your real keys. Coverage includes group totals, currency/status filtering,
missing optional data, cost ranking, concurrent provider startup, validation,
provider outages, missing keys, error-message redaction and the driving endpoint.

Passing mocked tests does not establish live coverage, fare accuracy, service
availability or upstream data licensing. Ignav data provenance remains unverified;
do not describe it as an established direct airline integration. Public deployment
also needs request limiting and a spending cap to protect API quotas.

Before the query-input revision, one live BER → DUS comparison for two adults
returned HTTP 200, one driving option and ten flight options, with no provider
issues. This confirms provider compatibility for that search, not universal route
coverage or checkout-price accuracy. The query interface and simplified ticket-only
comparison are tested with mocked provider responses. The installed
Starlette test client emits an httpx deprecation warning; tests still pass.

## Provider references and attribution

- [openrouteservice](https://openrouteservice.org/) by HeiGIT;
  map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
- [ORS restrictions](https://openrouteservice.org/restrictions/).
- [Ignav one-way documentation](https://ignav.com/docs/one-way),
  [response format](https://ignav.com/docs/response-format), and
  [public schema](https://ignav.com/api/openapi.json).

Keys belong only in environment variables. `.env` is ignored; `.env.example`
contains placeholders. Never share live HTTP exception traces containing
credential-bearing URLs or commit real provider response captures without review.

## Suggested commit checkpoint

`Add async flight-versus-driving comparison with partial failure handling`

Review the diff and run the tests before committing. Next checkpoint: validate
representative live quotes, then add a simple comparison page.
