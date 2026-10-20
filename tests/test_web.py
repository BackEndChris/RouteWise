import httpx
import pytest


def form_data(payload):
    # Browsers omit unchecked checkboxes and submit blank optional number inputs.
    data = {key: value for key, value in payload.items() if key != "include_ground_estimates"}
    data["include_ground_estimates"] = "true"
    return data


def test_page_load_does_not_call_providers_and_health_is_preserved(api, requests_sent):
    response = api.get("/app")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Find your way there." in response.text
    assert 'method="post"' in response.text
    assert 'name="fuel_price_per_liter"' in response.text
    assert api.get("/").json()["status"] == "ok"
    assert not requests_sent


def test_form_renders_all_modes_ranges_and_disclaimers(api, payload, requests_sent):
    response = api.post("/app", data=form_data(payload))
    assert response.status_code == 200
    for text in ["Fuel estimate", "Flight quote", "Coach", "Intercity train", "Planning range:",
                 "Service availability has not been checked", "Supply, demand", "138.96", "77.20"]:
        assert text in response.text
    assert "Journey time unavailable" in response.text
    assert "does not identify the cheapest available ticket" in response.text
    assert "Using your manual fuel price" in response.text
    assert len(requests_sent) == 4


def test_blank_optional_overrides_use_presets_and_show_fuel_attribution(api, payload):
    data = form_data(payload)
    data.update(consumption_l_per_100km="", fuel_price_per_liter="", vehicle_type="van")
    response = api.post("/app", data=data)
    assert response.status_code == 200
    assert "10.0 L/100 km" in response.text
    assert "Example station" in response.text
    assert "Tankerkönig" in response.text


def test_unchecked_ground_estimates_checkbox_opts_out(api, payload):
    data = form_data(payload)
    data.pop("include_ground_estimates")
    response = api.post("/app", data=data)
    assert response.status_code == 200
    assert 'class="fare-range"' not in response.text


@pytest.mark.parametrize("field,value", [("passengers", "0"), ("departure_date", "2000-01-01"),
                                        ("origin_airport", "invalid"), ("fuel_price_per_liter", "NaN")])
def test_invalid_form_stays_html_retains_values_and_does_not_call_providers(api, payload, requests_sent, field, value):
    data = form_data(payload)
    data[field] = value
    response = api.post("/app", data=data)
    assert response.status_code == 422
    assert "Please check your details" in response.text
    assert "Berlin, Germany" in response.text
    assert 'name="include_ground_estimates" value="true" checked' in response.text
    assert not requests_sent


def test_partial_results_and_total_outage_are_html(api, payload, upstream):
    upstream["flight"] = httpx.Response(500)
    response = api.post("/app", data=form_data(payload))
    assert response.status_code == 200
    assert "Some results are unavailable" in response.text
    assert "Fuel estimate" in response.text
    upstream["route"] = httpx.Response(500)
    response = api.post("/app", data=form_data(payload))
    assert response.status_code == 503
    assert "We couldn’t complete this comparison" in response.text


def test_input_and_provider_strings_are_escaped(api, payload, upstream):
    data = form_data(payload)
    data["start"] = '<script>alert("input")</script>'
    upstream["flight"]["itineraries"][0]["outbound"]["carrier"] = '<script>alert("provider")</script>'
    response = api.post("/app", data=data)
    assert response.status_code == 200
    assert "<script>" not in response.text
    assert "&lt;script&gt;" in response.text


def test_stylesheet_is_served_locally(api):
    response = api.get("/static/style.css")
    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]
