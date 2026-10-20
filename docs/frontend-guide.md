# Reviewing the RouteWise page

The page is available at `/app`. The JSON health check remains at `/`, and the
existing API routes and Swagger documentation remain available.

## Follow one request

1. `GET /app` in `main.py` sends `comparison.html` to the browser with initial
   form values. Opening this page makes no travel-provider requests.
2. Each HTML input's `name` matches a field in `ComparisonRequest`. Clicking
   **Compare my journey** submits those names and values to `POST /app`.
3. The route reads the submitted form. Empty fuel/consumption overrides are
   omitted so the existing model defaults apply. An unchecked checkbox is
   interpreted as false because browsers do not submit unchecked checkboxes.
4. `ComparisonRequest.model_validate(data)` applies the same validation as the
   API. Invalid inputs render the form again with an error list and the entered
   values; no providers are called.
5. Valid input goes to the existing `compare_travel` service. The route does not
   calculate costs or call itself through HTTP.
6. Jinja receives the result. `results.html` loops over `result.options` and
   renders cards. A new HTML document returns to the browser, which reloads.

## What the files do

- `main.py`: two small HTML routes, the template engine and a static-file mount.
- `templates/comparison.html`: the page structure and ordinary HTML form.
- `templates/results.html`: the empty state, issues and comparison cards.
- `static/style.css`: RouteWise colours, spacing and responsive presentation.
- `tests/test_web.py`: form validation, result rendering, partial outages,
  optional defaults, HTML escaping and static-file delivery using mocked APIs.

In Jinja, `{{ value }}` displays a value; `{% if ... %}` selects content;
`{% for ... %}` repeats content; `{% include ... %}` inserts another template.
HTML templates escape values automatically, including user/provider strings.
No `safe` filters or user-supplied HTML are used. Monetary display formatting
does not recalculate the service's Decimal amounts.

Bootstrap is a prewritten CSS toolkit. Classes such as `row`, `col-lg-5`,
`form-control` and `btn` supply the grid, input and button styles. Bootstrap
5.3.8 CSS is loaded from jsDelivr with an integrity hash from its official
documentation. The small RouteWise stylesheet is served locally. There is no
Bootstrap JavaScript, npm build, browser API client or frontend framework.
The browser needs internet access for Bootstrap's CDN styling; the form and
server-rendered content still work without it, with reduced styling.

## What users see

Flight quotes, driving fuel estimates and modelled train/coach fares have
different labels. Both group and per-person costs are shown. Fare guesses show
their scenario ranges and warning text immediately; all assumptions and cost
breakdowns are available in native HTML `details` elements. Unknown times and
baggage are labelled as unavailable, not replaced with invented values. Automatic
fuel results display the station, retrieval time, cache state and attribution.

Provider issues appear alongside usable results; a total outage is an HTML page
with HTTP 503. Validation failures use HTML with HTTP 422. The browser's normal
navigation indicator shows activity during submission; the button is not a
custom asynchronous loading widget. On a narrow screen the form appears above
the results. Refreshing a submitted page may prompt a resubmission and make
new provider calls, as with ordinary POST forms.

## Dependencies and references

`Jinja2` renders HTML templates. `python-multipart` allows Starlette/FastAPI to
read form submissions. Both are pinned in `requirements.txt`.

- [FastAPI templates](https://fastapi.tiangolo.com/advanced/templates/)
- [Bootstrap quick start](https://getbootstrap.com/docs/5.3/getting-started/introduction/)
- [Bootstrap licence](https://github.com/twbs/bootstrap/blob/v5.3.8/LICENSE)

The interface uses Bootstrap components with original RouteWise markup and a
small stylesheet, rather than a downloaded travel theme. Bootstrap is MIT
licensed; its CSS distribution retains its own licence header on the CDN.
Public deployment still needs the request limiting and quota controls described
in the README.
