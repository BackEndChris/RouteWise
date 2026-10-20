import asyncio
import json
from copy import deepcopy
from decimal import Decimal

import httpx
import pytest

from models import ComparisonRequest
from services.comparison import compare_travel
from services.driving import calculate_fuel_cost


def flight_request(requests_sent):
    return json.loads(next(request.content for request in requests_sent if request.url.host == "ignav.com"))


def test_comparison_normalizes_group_costs_and_journey_times(api, payload, requests_sent):
    response = api.post("/compare", params=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["partial"] is False
    assert body["issues"] == []
    driving, flight = body["options"]
    assert driving["mode"] == "car"
    assert driving["fuel_cost"] == "65.52"
    assert driving["cost_per_person"] == "32.76"
    assert driving["duration_minutes"] == 331
    assert flight["total_cost"] == "100.00"
    assert flight["cost_per_person"] == "50.00"
    assert flight["ticket_cost"] == "100.00"  # The group quote is not multiplied again.
    assert flight["cost_breakdown"] == {"tickets": "100.00"}
    assert flight["duration_minutes"] == 75
    assert flight["checked_bags"] is None
    assert flight["observed_at"] == "2026-10-20T10:00:00Z"
    sent = flight_request(requests_sent)
    assert sent["adults"] == 2
    assert sent["market"] == "DE"
    assert sent["departure_date"] == payload["departure_date"]
    assert sent["allow_self_transfer"] is False


@pytest.mark.parametrize("ticket_cost,cheapest_mode", [(50, "flight"), (100, "car")])
def test_ranking_compares_ticket_cost_with_driving_fuel(api, payload, upstream, ticket_cost, cheapest_mode):
    upstream["flight"]["itineraries"][0]["price"]["amount"] = ticket_cost
    assert api.post("/compare", params=payload).json()["options"][0]["mode"] == cheapest_mode


def test_provider_timeout_retains_driving_and_does_not_expose_secrets(api, payload, upstream):
    upstream["flight"] = httpx.ReadTimeout("Sensitive internal details test-secret")
    response = api.post("/compare", params=payload)
    assert response.status_code == 200
    assert [option["mode"] for option in response.json()["options"]] == ["car"]
    assert response.json()["partial"] is True
    assert response.json()["issues"][0]["code"] == "timeout"
    assert "test-secret" not in response.text


def test_geocoding_failure_retains_flights(api, payload, upstream):
    upstream["geocode"] = {"features": []}
    body = api.post("/compare", params=payload).json()
    assert [option["mode"] for option in body["options"]] == ["flight"]
    assert body["issues"][0]["code"] == "location_not_found"


def test_missing_keys_produce_structured_unavailability(api, payload, monkeypatch, requests_sent):
    monkeypatch.delenv("ORS_API_KEY")
    monkeypatch.delenv("IGNAV_API_KEY")
    response = api.post("/compare", params=payload)
    assert response.status_code == 503
    assert response.json()["options"] == []
    assert {issue["code"] for issue in response.json()["issues"]} == {"not_configured"}
    assert not requests_sent


@pytest.mark.parametrize("provider", ["route", "flight"])
@pytest.mark.parametrize("failure,code", [
    (httpx.Response(429, json={"secret": "do-not-expose"}), "rate_limited"),
    (httpx.Response(500, text="secret-upstream-message"), "http_error"),
    (httpx.Response(200, text="not JSON"), "invalid_response"),
    (httpx.Response(200, json=[]), "invalid_response"),
])
def test_bad_provider_responses_do_not_lose_other_mode(api, payload, upstream, provider, failure, code):
    upstream[provider] = failure
    response = api.post("/compare", params=payload)
    assert response.status_code == 200
    assert len(response.json()["options"]) == 1
    assert response.json()["issues"][0]["code"] == code
    assert "secret" not in response.text


def test_empty_flights_is_not_a_provider_exception(api, payload, upstream):
    upstream["flight"] = {"itineraries": []}
    response = api.post("/compare", params=payload)
    assert response.status_code == 200
    assert response.json()["issues"][0]["code"] == "no_results"
    assert response.json()["options"][0]["mode"] == "car"


def test_unusable_fares_are_excluded_without_losing_valid_fares(api, payload, upstream, itinerary):
    fares = []
    for change in ({"currency": "USD"}, {"status": "unverified"}, {"amount": 0}, {"amount": "NaN"}):
        fare = deepcopy(itinerary)
        fare["price"].update(change)
        fares.append(fare)
    upstream["flight"]["itineraries"].extend(fares + [{"outbound": None}])
    body = api.post("/compare", params=payload).json()
    assert len(body["options"]) == 2
    assert body["issues"][0]["code"] == "excluded_fares"
    assert "5" in body["issues"][0]["message"]


def test_unknown_duration_remains_unknown(api, payload, upstream):
    del upstream["flight"]["itineraries"][0]["outbound"]["duration_minutes"]
    flight = next(option for option in api.post("/compare", params=payload).json()["options"] if option["mode"] == "flight")
    assert flight["duration_minutes"] is None


def test_all_providers_failing_returns_503(api, payload, upstream):
    upstream["route"] = httpx.Response(500)
    upstream["flight"] = httpx.Response(500)
    response = api.post("/compare", params=payload)
    assert response.status_code == 503
    assert response.json()["options"] == []
    assert {issue["provider"] for issue in response.json()["issues"]} == {"ors", "ignav"}


@pytest.mark.parametrize("route", [
    {}, {"features": None}, {"features": []},
    {"features": [{"properties": {"summary": {"distance": -1, "duration": 100}}}]},
    {"features": [{"properties": {"summary": {"distance": 1000, "duration": -1}}}]},
])
def test_malformed_routes_preserve_flight_options(api, payload, upstream, route):
    upstream["route"] = route
    response = api.post("/compare", params=payload)
    assert response.status_code == 200
    assert [option["mode"] for option in response.json()["options"]] == ["flight"]


@pytest.mark.parametrize("field,value", [("bags", None), ("requires_self_transfer", None)])
def test_nullable_flight_fields_are_supported(api, payload, upstream, field, value):
    upstream["flight"]["itineraries"][0][field] = value
    assert len(api.post("/compare", params=payload).json()["options"]) == 2


def test_wrong_airport_self_transfer_and_extreme_prices_are_excluded(api, payload, upstream, itinerary):
    wrong_airport = deepcopy(itinerary)
    wrong_airport["outbound"]["segments"][0]["arrival_airport"] = "FRA"
    self_transfer = deepcopy(itinerary)
    self_transfer["requires_self_transfer"] = True
    expensive = deepcopy(itinerary)
    expensive["price"]["amount"] = "1e100"
    upstream["flight"]["itineraries"] = [wrong_airport, self_transfer, expensive]
    body = api.post("/compare", params=payload).json()
    assert [option["mode"] for option in body["options"]] == ["car"]
    assert body["issues"][0]["code"] == "excluded_fares"


@pytest.mark.parametrize("field,value", [
    ("start", "   "), ("origin_airport", "Berlin"), ("destination_airport", "BER"),
    ("departure_date", "2000-01-01"), ("departure_date", "not-a-date"),
    ("passengers", 0), ("passengers", 6), ("passengers", 1.5), ("passengers", True),
    ("fuel_price_per_liter", 0), ("fuel_price_per_liter", "NaN"),
    ("consumption_l_per_100km", -1), ("consumption_l_per_100km", "Infinity"),
])
def test_invalid_searches_are_rejected_before_provider_calls(api, payload, requests_sent, field, value):
    payload[field] = value
    assert api.post("/compare", params=payload).status_code == 422
    assert not requests_sent


def test_airport_codes_accept_lowercase(api, payload, requests_sent):
    payload["origin_airport"] = " ber "
    assert api.post("/compare", params=payload).status_code == 200
    assert flight_request(requests_sent)["origin"] == "BER"


def test_swagger_exposes_individual_query_fields(api, payload):
    operation = api.get("/openapi.json").json()["paths"]["/compare"]["post"]
    assert "requestBody" not in operation
    assert {parameter["name"] for parameter in operation["parameters"]} == set(payload)
    assert all(parameter["in"] == "query" for parameter in operation["parameters"])


@pytest.mark.parametrize("removed_field", ["airport_access_cost", "airport_access_minutes", "airport_buffer_minutes"])
def test_removed_airport_parameters_are_rejected(api, payload, requests_sent, removed_field):
    payload[removed_field] = 0
    assert api.post("/compare", params=payload).status_code == 422
    assert not requests_sent


def test_driving_endpoint_is_preserved(api):
    response = api.get("/driving-route", params={
        "start": "Berlin", "end": "Düsseldorf", "passengers": 2,
        "consumption_l_per_100km": "6.5", "fuel_price_per_liter": "1.8",
    })
    assert response.status_code == 200
    assert response.json()["fuel_cost"] == "65.52"


def test_fuel_calculation_rounds_half_up_without_early_distance_rounding():
    assert calculate_fuel_cost(100, Decimal("1"), Decimal("1.005")) == Decimal("1.01")
    assert calculate_fuel_cost(560.049, Decimal("6.5"), Decimal("1.8")) == Decimal("65.53")


def test_providers_start_concurrently(monkeypatch, payload, upstream):
    monkeypatch.setenv("ORS_API_KEY", "test-key")
    monkeypatch.setenv("IGNAV_API_KEY", "test-key")

    async def run():
        driving_started = asyncio.Event()
        flight_started = asyncio.Event()

        async def handler(request):
            if request.url.host == "ignav.com":
                flight_started.set()
                await asyncio.wait_for(driving_started.wait(), timeout=2)
                return httpx.Response(200, json=upstream["flight"])
            driving_started.set()
            await asyncio.wait_for(flight_started.wait(), timeout=2)
            key = "geocode" if request.url.path.endswith("/search") else "route"
            return httpx.Response(200, json=upstream[key])

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await compare_travel(client, ComparisonRequest.model_validate(payload))
        assert len(result.options) == 2
        assert not result.issues

    asyncio.run(run())
