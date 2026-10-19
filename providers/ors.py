from fastapi import HTTPException
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("ORS_API_KEY")

url = "https://api.heigit.org/openrouteservice/v2/directions/driving-car"

GEOCODE_URL = "https://api.heigit.org/pelias/v1/search"

def geocode_location(location: str):
    params = {
        "api_key": API_KEY,
        "text": location,
        "size": 1,
    }

    response = httpx.get(GEOCODE_URL, params=params)
    response.raise_for_status()

    data = response.json()

    if not data["features"]:
        return None

    coordinates = data["features"][0]["geometry"]["coordinates"]

    return coordinates

def get_driving_route(start: str, end: str):
    start_coords = geocode_location(start)
    end_coords = geocode_location(end)

    if start_coords is None:
        raise HTTPException(
        status_code=404,
        detail=f"Start location '{start}' not found"
        )

    if end_coords is None:
        raise HTTPException(
        status_code=404,
        detail=f"End location '{end}' not found"
        )

    
    start_string = f"{start_coords[0]},{start_coords[1]}"
    end_string = f"{end_coords[0]},{end_coords[1]}"

    params = {
        "api_key": API_KEY,
        "start": start_string,
        "end": end_string,
    }

    response = httpx.get(url, params=params)
    response.raise_for_status()

    data = response.json()
    summary = data["features"][0]["properties"]["summary"]

    distance_km = summary["distance"] / 1000

    duration_seconds = summary["duration"]
    duration_hours = int(duration_seconds // 3600)
    duration_minutes = int((duration_seconds % 3600) // 60)

    return {
        "distance_km": round(distance_km, 1),
        "duration_hours": duration_hours,
        "duration_minutes": duration_minutes,
    }

