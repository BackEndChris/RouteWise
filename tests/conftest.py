from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from main import app, get_http_client


@pytest.fixture
def payload():
    return {
        "start": "Berlin, Germany",
        "end": "Düsseldorf, Germany",
        "origin_airport": "BER",
        "destination_airport": "DUS",
        "departure_date": (datetime.now(timezone.utc).date() + timedelta(days=14)).isoformat(),
        "passengers": 2,
        "consumption_l_per_100km": "6.5",
        "fuel_price_per_liter": "1.80",
    }


@pytest.fixture
def itinerary():
    return {
        "price": {"amount": 100, "currency": "EUR", "status": "verified"},
        "outbound": {
            "carrier": "Example Air",
            "duration_minutes": 75,
            "segments": [{"departure_airport": "BER", "arrival_airport": "DUS"}],
        },
        "cabin_class": "economy",
        "requires_self_transfer": False,
        "ignav_id": "example-itinerary",
    }


@pytest.fixture
def upstream(itinerary):
    return {
        "geocode": {"features": [{"geometry": {"coordinates": [13.4, 52.5]}}]},
        "route": {"features": [{"properties": {"summary": {"distance": 560000, "duration": 19801}}}]},
        "flight": {"itineraries": [itinerary], "observed_at": "2026-10-20T10:00:00Z"},
    }


@pytest.fixture
def requests_sent():
    return []


@pytest.fixture
def api(monkeypatch, upstream, requests_sent):
    monkeypatch.setenv("ORS_API_KEY", "test-ors-key")
    monkeypatch.setenv("IGNAV_API_KEY", "test-ignav-key")

    def handler(request):
        requests_sent.append(request)
        if request.url.host == "ignav.com" and request.url.path == "/api/fares/one-way":
            key = "flight"
        elif request.url.host == "api.heigit.org" and request.url.path == "/pelias/v1/search":
            key = "geocode"
        elif request.url.host == "api.heigit.org" and request.url.path.endswith("/driving-car"):
            key = "route"
        else:
            pytest.fail(f"Unexpected provider URL: {request.url.host}{request.url.path}")
        result = upstream[key]
        if isinstance(result, Exception):
            raise result
        if isinstance(result, httpx.Response):
            return result
        return httpx.Response(200, json=result)

    async def mock_client():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            yield client

    app.dependency_overrides[get_http_client] = mock_client
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
