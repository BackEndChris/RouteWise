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


async def geocode_location(client: httpx.AsyncClient, location: str, api_key: str, label: str = "location") -> list[float]:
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
        return [longitude, latitude]
    except (KeyError, IndexError, TypeError, ValueError):
        raise ProviderError("ors", "invalid_response", "The geocoder returned invalid coordinates.") from None


async def get_driving_route(client: httpx.AsyncClient, start: str, end: str) -> DrivingRoute:
    api_key = os.getenv("ORS_API_KEY")
    if not api_key:
        raise ProviderError("ors", "not_configured", "ORS_API_KEY is not configured.")

    start_coords = await geocode_location(client, start, api_key, label="origin")
    end_coords = await geocode_location(client, end, api_key, label="destination")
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
            distance_km=float(summary["distance"]) / 1000,
            duration_minutes=math.ceil(seconds / 60),
        )
    except (KeyError, IndexError, TypeError, ValueError, ValidationError):
        raise ProviderError("ors", "invalid_response", "The routing provider returned invalid route data.") from None
