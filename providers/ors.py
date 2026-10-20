import math
import os

import httpx
from pydantic import BaseModel, Field, ValidationError

from providers.errors import ProviderError
from providers.http import request_json


URL = "https://api.heigit.org/openrouteservice/v2/directions/driving-car"
GEOCODE_URL = "https://api.heigit.org/pelias/v1/search"


class DrivingRoute(BaseModel):
    distance_km: float = Field(ge=0, le=6000, allow_inf_nan=False)
    duration_minutes: int = Field(ge=0)
    origin_coordinates: tuple[float, float]
    origin_country_code: str | None = None
    destination_country_code: str | None = None


class GeocodedLocation(BaseModel):
    coordinates: list[float]
    country_code: str | None = None


async def geocode_location(client: httpx.AsyncClient, location: str, api_key: str, label: str = "location") -> GeocodedLocation:
    data = await request_json(
        client, "ors", "GET", GEOCODE_URL,
        retry_timeout=True, operation=f"ORS {label} geocoding request",
        params={"api_key": api_key, "text": location, "size": 1},
    )
    try:
        features = data["features"]
        if not isinstance(features, list):
            raise ValueError
        if not features:
            raise ProviderError("ors", "location_not_found", f"Location '{location}' was not found.")
        coordinates = features[0]["geometry"]["coordinates"]
        longitude, latitude = map(float, coordinates)
        if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
            raise ValueError
        properties = features[0].get("properties") or {}
        country = properties.get("country_a") if isinstance(properties, dict) else None
        return GeocodedLocation(
            coordinates=[longitude, latitude],
            country_code=country.upper() if isinstance(country, str) else None,
        )
    except (KeyError, IndexError, TypeError, ValueError):
        raise ProviderError("ors", "invalid_response", "The geocoder returned invalid coordinates.") from None


async def get_driving_route(client: httpx.AsyncClient, start: str, end: str) -> DrivingRoute:
    api_key = os.getenv("ORS_API_KEY")
    if not api_key:
        raise ProviderError("ors", "not_configured", "ORS_API_KEY is not configured.")

    origin = await geocode_location(client, start, api_key, label="origin")
    destination = await geocode_location(client, end, api_key, label="destination")
    start_coords, end_coords = origin.coordinates, destination.coordinates
    data = await request_json(
        client, "ors", "GET", URL,
        retry_timeout=True, operation="ORS directions request",
        params={
            "api_key": api_key,
            "start": f"{start_coords[0]},{start_coords[1]}",
            "end": f"{end_coords[0]},{end_coords[1]}",
        },
    )
    try:
        features = data["features"]
        if not isinstance(features, list):
            raise ValueError
        if not features:
            raise ProviderError("ors", "no_results", "No driving route was found.")
        summary = features[0]["properties"]["summary"]
        seconds = float(summary["duration"])
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError
        return DrivingRoute(
            origin_coordinates=tuple(start_coords),
            origin_country_code=origin.country_code,
            destination_country_code=destination.country_code,
            distance_km=float(summary["distance"]) / 1000,
            duration_minutes=math.ceil(seconds / 60),
        )
    except (KeyError, IndexError, TypeError, ValueError, ValidationError):
        raise ProviderError("ors", "invalid_response", "The routing provider returned invalid route data.") from None
