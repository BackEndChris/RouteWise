import asyncio

import httpx
import pytest

from main import app, get_fuel_provider
from providers.tankerkoenig import TankerProvider


def automatic(payload):
    return {key: value for key, value in payload.items() if key not in {"consumption_l_per_100km", "fuel_price_per_liter"}}


def driving_option(response):
    assert response.status_code == 200
    return next(option for option in response.json()["options"] if option["mode"] == "car")


def fuel_requests(requests_sent):
    return [request for request in requests_sent if request.url.host == "creativecommons.tankerkoenig.de"]


@pytest.mark.parametrize("vehicle,consumption,total", [("car", "7.0", "68.95"), ("van", "10.0", "98.50")])
def test_automatic_prices_and_consumption_presets(api, payload, requests_sent, vehicle, consumption, total):
    params = automatic(payload)
    params["vehicle_type"] = vehicle
    option = driving_option(api.post("/compare", params=params))
    assert option["vehicle_type"] == vehicle
    assert option["consumption_l_per_100km"] == consumption
    assert option["consumption_source"] == "preset"
    assert option["fuel_cost"] == total
    quote = option["fuel_price"]
    assert quote["source"] == "tankerkoenig"
    assert quote["price_per_liter"] == "1.759"  # Keep station price precision.
    assert quote["station"]["id"] == "nearby"  # Nearest open, not cheapest or closed.
    assert quote["station"]["address"] == "Example Street 1 10115 Berlin"
    assert quote["retrieved_at"]
    assert quote["cached"] is False
    assert "Tankerkönig" in quote["attribution"]
    request = fuel_requests(requests_sent)[0]
    assert request.url.params["type"] == "all"
    assert request.url.params["rad"] == "5"
    assert request.url.params["lng"] == "13.4"
    assert request.url.params["lat"] == "52.5"
    assert len(requests_sent) == 5  # Existing ORS coordinates are reused.


def test_consumption_override_works_with_automatic_fuel(api, payload):
    params = automatic(payload)
    params.update(vehicle_type="van", consumption_l_per_100km="6.5")
    option = driving_option(api.post("/compare", params=params))
    assert option["consumption_source"] == "manual"
    assert option["consumption_l_per_100km"] == "6.5"
    assert option["fuel_cost"] == "64.03"


def test_manual_fuel_price_skips_lookup_and_does_not_need_tanker_key(api, payload, requests_sent, monkeypatch):
    monkeypatch.delenv("TANKER_API_KEY")
    del payload["consumption_l_per_100km"]
    option = driving_option(api.post("/compare", params=payload))
    assert option["fuel_cost"] == "70.56"
    assert option["consumption_source"] == "preset"
    assert option["fuel_price"]["source"] == "manual"
    assert option["fuel_price"]["station"] is None
    assert option["fuel_price"]["retrieved_at"] is None
    assert not fuel_requests(requests_sent)


def test_cached_station_search_supports_repeated_searches_and_different_fuels(api, payload, requests_sent):
    params = automatic(payload)
    first = driving_option(api.post("/compare", params=params))["fuel_price"]
    params["fuel_type"] = "diesel"
    second = driving_option(api.post("/compare", params=params))["fuel_price"]
    assert first["price_per_liter"] == "1.759"
    assert second["price_per_liter"] == "1.649"
    assert second["cached"] is True
    assert second["retrieved_at"] == first["retrieved_at"]
    assert len(fuel_requests(requests_sent)) == 1


def test_shared_cooldown_preserves_flights_and_manual_override(api, payload, upstream, requests_sent):
    params = automatic(payload)
    driving_option(api.post("/compare", params=params))
    upstream["geocode"]["features"][0]["geometry"]["coordinates"] = [11.5, 48.1]
    second = api.post("/compare", params=params)
    assert second.status_code == 200
    assert [option["mode"] for option in second.json()["options"]] == ["flight"]
    assert second.json()["issues"][0]["provider"] == "tankerkoenig"
    assert second.json()["issues"][0]["code"] == "rate_limited"
    assert len(fuel_requests(requests_sent)) == 1
    params["fuel_price_per_liter"] = "1.8"
    assert api.post("/compare", params=params).json()["issues"] == []
    assert len(fuel_requests(requests_sent)) == 1


def test_expired_cache_refreshes_on_demand(api, payload, requests_sent):
    now = [0.0]
    provider = TankerProvider(clock=lambda: now[0])
    app.dependency_overrides[get_fuel_provider] = lambda: provider
    params = automatic(payload)
    assert driving_option(api.post("/compare", params=params))["fuel_price"]["cached"] is False
    now[0] = 299
    assert driving_option(api.post("/compare", params=params))["fuel_price"]["cached"] is True
    now[0] = 301
    assert driving_option(api.post("/compare", params=params))["fuel_price"]["cached"] is False
    assert len(fuel_requests(requests_sent)) == 2


def test_concurrent_lookups_share_one_request(monkeypatch, upstream):
    monkeypatch.setenv("TANKER_API_KEY", "test-key")
    attempts = 0

    async def run():
        async def handler(request):
            nonlocal attempts
            attempts += 1
            await asyncio.sleep(0)
            return httpx.Response(200, json=upstream["fuel"])

        provider = TankerProvider()
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            results = await asyncio.gather(*(provider.lookup(client, 13.4, 52.5, "e10") for _ in range(4)))
        assert sum(result.cached for result in results) == 3

    asyncio.run(run())
    assert attempts == 1


@pytest.mark.parametrize("failure,code", [
    ({"ok": False, "message": "secret-key-in-message"}, "provider_error"),
    ({"ok": True, "stations": {}}, "invalid_response"),
    ({"ok": True, "stations": []}, "no_fuel_prices"),
    (httpx.Response(403, text="secret response body"), "http_error"),
    (httpx.Response(429), "rate_limited"),
    (httpx.ReadTimeout("secret credential-bearing URL"), "timeout"),
])
def test_fuel_failures_keep_flights_without_inventing_a_price(api, payload, upstream, requests_sent, failure, code):
    upstream["fuel"] = failure
    response = api.post("/compare", params=automatic(payload))
    assert response.status_code == 200
    assert [option["mode"] for option in response.json()["options"]] == ["flight"]
    assert response.json()["partial"] is True
    assert response.json()["issues"][0]["provider"] == "tankerkoenig"
    assert response.json()["issues"][0]["code"] == code
    assert len(fuel_requests(requests_sent)) == 1  # Never retry the limited fuel API.
    assert "secret" not in response.text


def test_missing_tanker_key_keeps_flights(api, payload, requests_sent, monkeypatch):
    monkeypatch.delenv("TANKER_API_KEY")
    response = api.post("/compare", params=automatic(payload))
    assert response.json()["issues"][0]["code"] == "not_configured"
    assert [option["mode"] for option in response.json()["options"]] == ["flight"]
    assert not fuel_requests(requests_sent)


def test_unusable_station_entries_are_skipped(api, payload, upstream):
    valid = upstream["fuel"]["stations"][1]
    upstream["fuel"]["stations"] = [None, {}, {**valid, "dist": -1},
        {**valid, "dist": 0.2, "e10": False}, {**valid, "dist": 0.3, "e10": "NaN"}, valid]
    option = driving_option(api.post("/compare", params=automatic(payload)))
    assert option["fuel_price"]["station"]["distance_from_origin_km"] == 0.5


def test_standalone_driving_defaults_use_automatic_fuel(api):
    response = api.get("/driving-route", params={"start": "Berlin", "end": "Düsseldorf"})
    assert response.status_code == 200
    assert response.json()["fuel_price"]["source"] == "tankerkoenig"
    assert response.json()["consumption_l_per_100km"] == "7.0"


def test_standalone_driving_reports_no_fuel_prices(api, upstream):
    upstream["fuel"] = {"ok": True, "stations": []}
    response = api.get("/driving-route", params={"start": "Berlin", "end": "Düsseldorf"})
    assert response.status_code == 503
    assert response.json()["detail"]["provider"] == "tankerkoenig"


@pytest.mark.parametrize("field,value", [("vehicle_type", "truck"), ("fuel_type", "electric"), ("fuel_price_per_liter", "0"), ("consumption_l_per_100km", "0")])
def test_invalid_fuel_inputs_are_rejected(api, payload, requests_sent, field, value):
    params = automatic(payload)
    params[field] = value
    assert api.post("/compare", params=params).status_code == 422
    assert not requests_sent


def test_swagger_has_vehicle_and_fuel_dropdowns_and_optional_overrides(api):
    schema = api.get("/openapi.json").json()
    for path, method in [("/compare", "post"), ("/driving-route", "get")]:
        params = {item["name"]: item for item in schema["paths"][path][method]["parameters"]}
        assert params["vehicle_type"]["schema"]["enum"] == ["car", "van"]
        assert params["fuel_type"]["schema"]["enum"] == ["e5", "e10", "diesel"]
        assert params["fuel_price_per_liter"]["required"] is False
        assert params["consumption_l_per_100km"]["required"] is False
