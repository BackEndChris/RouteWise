import asyncio

import httpx
import pytest

from providers.errors import ProviderError
from providers.http import request_json
from providers.ors import get_driving_route


@pytest.mark.parametrize("stage", ["origin", "destination", "directions"])
def test_ors_recovers_from_one_transient_timeout(monkeypatch, stage):
    monkeypatch.setenv("ORS_API_KEY", "test-key")
    attempts = {"origin": 0, "destination": 0, "directions": 0}

    def handler(request):
        if request.url.path.endswith("/search"):
            current = "origin" if request.url.params["text"] == "Berlin" else "destination"
            data = {"features": [{"geometry": {"coordinates": [13.4, 52.5]}}]}
        else:
            current = "directions"
            data = {"features": [{"properties": {"summary": {"distance": 560000, "duration": 19801}}}]}
        attempts[current] += 1
        if current == stage and attempts[current] == 1:
            raise httpx.ReadTimeout("secret credential-bearing details")
        return httpx.Response(200, json=data)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            route = await get_driving_route(client, "Berlin", "Düsseldorf")
        assert route.distance_km == 560

    asyncio.run(run())
    assert attempts[stage] == 2
    assert sum(attempts.values()) == 4


def test_persistent_ors_timeout_is_bounded_and_identifies_stage(api, upstream, requests_sent):
    upstream["geocode"] = httpx.ConnectTimeout("secret-upstream-url")
    response = api.get("/driving-route", params={
        "start": "Berlin", "end": "Düsseldorf", "passengers": 1,
        "consumption_l_per_100km": "6.5", "fuel_price_per_liter": "1.80",
    })
    assert response.status_code == 503
    assert len(requests_sent) == 2
    detail = response.json()["detail"]
    assert detail["code"] == "timeout"
    assert "origin geocoding" in detail["message"]
    assert "One retry also failed" in detail["message"]
    assert "secret" not in response.text


@pytest.mark.parametrize("method,failure", [
    ("POST", httpx.ReadTimeout("timeout")),
    ("GET", httpx.PoolTimeout("pool full")),
    ("GET", httpx.Response(429)),
])
def test_post_pool_and_rate_limit_failures_are_not_retried(method, failure):
    attempts = 0

    def handler(request):
        nonlocal attempts
        attempts += 1
        if isinstance(failure, Exception):
            raise failure
        return failure

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(ProviderError):
                await request_json(client, "ors", method, "https://example.test", retry_timeout=True)

    asyncio.run(run())
    assert attempts == 1


def test_driving_swagger_documents_failure_response(api):
    responses = api.get("/openapi.json").json()["paths"]["/driving-route"]["get"]["responses"]
    assert {"200", "404", "503"} <= set(responses)
