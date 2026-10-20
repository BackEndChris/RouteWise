from decimal import Decimal

import httpx
import pytest

from providers.errors import ProviderError
from providers.ors import DrivingRoute
from services.ground_estimates import estimate_ground_fares


def route(distance=560, origin="DEU", destination="DEU"):
    return DrivingRoute(distance_km=distance, duration_minutes=331,
                        origin_coordinates=(13.4, 52.5),
                        origin_country_code=origin, destination_country_code=destination)


def test_group_ranges_and_unknown_journey_details():
    bus, train = estimate_ground_fares(route(), 2)
    assert bus.cost_per_person == Decimal("38.60")
    assert bus.total_cost == Decimal("77.20")
    assert bus.estimated_per_person_range.low == Decimal("25.09")
    assert bus.estimated_total_range.high == Decimal("138.96")
    assert train.cost_per_person == Decimal("77.20")
    assert train.total_cost == Decimal("154.40")
    assert train.estimated_total_range.low == Decimal("77.20")
    for option in (bus, train):
        assert option.duration_minutes is None
        assert option.service_availability == "not_checked"
        assert option.price_basis == "distance_estimate"
        assert option.distance_basis == "ors_road_distance"
        text = " ".join(option.assumptions)
        assert "Supply and demand" in text
        assert "actual fares may fall outside" in text
        assert "not a statistical confidence interval" in text


@pytest.mark.parametrize("distance", [100, 287.9244, 570.2384, 585.5635, 800])
@pytest.mark.parametrize("passengers", [1, 3, 5])
def test_scenarios_are_ordered_and_group_totals_match(distance, passengers):
    for option in estimate_ground_fares(route(distance), passengers):
        assert option.estimated_per_person_range.low <= option.cost_per_person <= option.estimated_per_person_range.high
        assert option.estimated_total_range.low <= option.total_cost <= option.estimated_total_range.high
        assert option.total_cost == option.cost_per_person * passengers
        assert option.estimated_total_range.low == option.estimated_per_person_range.low * passengers
        assert option.estimated_total_range.high == option.estimated_per_person_range.high * passengers


@pytest.mark.parametrize("distance", [0, 99.99, 800.01, 6000])
def test_distances_outside_model_scope_are_not_extrapolated(distance):
    with pytest.raises(ProviderError) as error:
        estimate_ground_fares(route(distance), 1)
    assert error.value.code == "unsupported_distance"


@pytest.mark.parametrize("origin,destination", [(None, "DEU"), ("DEU", None), ("FR", "DEU"), ("DEU", "AUT")])
def test_unknown_and_international_locations_are_not_priced_as_german(origin, destination):
    with pytest.raises(ProviderError) as error:
        estimate_ground_fares(route(origin=origin, destination=destination), 1)
    assert error.value.code == "unsupported_geography"


def test_default_comparison_adds_estimates_without_extra_provider_calls(api, payload, requests_sent):
    payload.pop("include_ground_estimates")
    response = api.post("/compare", params=payload)
    assert response.status_code == 200
    body = response.json()
    assert not body["partial"]
    assert [option["mode"] for option in body["options"]] == ["car", "bus", "flight", "train"]
    assert [option["price_basis"] for option in body["options"]] == ["fuel_estimate", "distance_estimate", "provider_quote", "distance_estimate"]
    assert "does not identify the cheapest available ticket" in body["ranking_note"]
    assert len(requests_sent) == 4  # Two geocodes, one ORS route, one flight search.


def test_fuel_failure_preserves_distance_based_estimates(api, payload, upstream, requests_sent):
    payload.pop("include_ground_estimates")
    payload.pop("fuel_price_per_liter")
    upstream["fuel"] = httpx.Response(500)
    body = api.post("/compare", params=payload).json()
    assert {option["mode"] for option in body["options"]} == {"bus", "train", "flight"}
    assert body["partial"]
    assert body["issues"][0]["provider"] == "tankerkoenig"
    assert sum(request.url.path.endswith("/driving-car") for request in requests_sent) == 1


def test_flight_failure_preserves_all_ground_modes(api, payload, upstream):
    payload.pop("include_ground_estimates")
    upstream["flight"] = httpx.Response(500)
    response = api.post("/compare", params=payload)
    assert response.status_code == 200
    assert {option["mode"] for option in response.json()["options"]} == {"bus", "train", "car"}


def test_ors_failure_does_not_invent_distance_or_fares(api, payload, upstream):
    payload.pop("include_ground_estimates")
    upstream["route"] = httpx.Response(500)
    body = api.post("/compare", params=payload).json()
    assert [option["mode"] for option in body["options"]] == ["flight"]
    assert [issue["provider"] for issue in body["issues"]] == ["ors"]


@pytest.mark.parametrize("country", [None, "FRA"])
def test_geography_gate_is_reported_without_losing_driving_and_flights(api, payload, upstream, country):
    payload.pop("include_ground_estimates")
    upstream["geocode"]["features"][0]["properties"]["country_a"] = country
    response = api.post("/compare", params=payload)
    assert response.status_code == 200
    body = response.json()
    assert {option["mode"] for option in body["options"]} == {"car", "flight"}
    assert body["issues"][0]["code"] == "unsupported_geography"


def test_unsupported_distance_and_opt_out(api, payload, upstream):
    payload["include_ground_estimates"] = True
    upstream["route"]["features"][0]["properties"]["summary"]["distance"] = 50000
    body = api.post("/compare", params=payload).json()
    assert body["issues"][0]["code"] == "unsupported_distance"
    payload["include_ground_estimates"] = False
    assert api.post("/compare", params=payload).json()["issues"] == []


def test_swagger_documents_estimates_and_exposes_four_modes(api):
    schema = api.get("/openapi.json").json()
    operation = schema["paths"]["/compare"]["post"]
    parameter = next(item for item in operation["parameters"] if item["name"] == "include_ground_estimates")
    assert parameter["schema"]["default"] is True
    assert "not quotes" in parameter["description"]
    mapping = schema["components"]["schemas"]["ComparisonResponse"]["properties"]["options"]["items"]["discriminator"]["mapping"]
    assert set(mapping) == {"car", "flight", "train", "bus"}
