"""One-off research distances. Run with --fetch to spend ORS requests.

No fare collection: this script only reuses RouteWise's official ORS adapter.
Successful geocodes and distances are saved so later research days can reuse them.
"""

import asyncio
import csv
import json
import os
from pathlib import Path
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import httpx
from dotenv import load_dotenv
from providers.errors import ProviderError
from providers.ors import URL, geocode_location
from providers.http import request_json

HERE = Path(__file__).resolve().parent


def read_csv(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


async def collect():
    load_dotenv(ROOT / ".env")
    key = os.getenv("ORS_API_KEY")
    if not key:
        raise SystemExit("ORS_API_KEY is not configured.")
    cache_path = HERE / "locations.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    distance_path = HERE / "distances.csv"
    fields = ["route_id", "distance_km", "origin_country", "destination_country", "status", "observed_at_utc"]
    distances = {row["route_id"]: row for row in read_csv("distances.csv")} if distance_path.exists() else {}

    def save():
        cache_path.write_text(json.dumps(cache, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        with distance_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(distances.values())

    async with httpx.AsyncClient(timeout=httpx.Timeout(30, connect=5)) as client:
        for city in read_csv("cities.csv"):
            if city["city_id"] in cache:
                continue
            try:
                location = await geocode_location(client, city["city"] + ", Germany", key)
                cache[city["city_id"]] = location.model_dump()
                save()
                print("Geocoded " + city["city"], flush=True)
            except ProviderError as exc:
                print("Geocode unavailable: " + city["city_id"] + " (" + exc.code + ")", flush=True)
            await asyncio.sleep(2)

        for route in read_csv("routes.csv"):
            route_id = route["route_id"]
            if distances.get(route_id, {}).get("status") == "ok":
                continue
            origin, destination = cache.get(route["origin_id"]), cache.get(route["destination_id"])
            row = {"route_id": route_id, "distance_km": "", "origin_country": "", "destination_country": "",
                   "status": "geocode_unavailable", "observed_at_utc": datetime.now(timezone.utc).isoformat()}
            if origin and destination:
                row.update(origin_country=origin.get("country_code"), destination_country=destination.get("country_code"))
                try:
                    response = await request_json(client, "ors", "GET", URL, params={
                        "api_key": key,
                        "start": ",".join(map(str, origin["coordinates"])),
                        "end": ",".join(map(str, destination["coordinates"])),
                    })
                    km = float(response["features"][0]["properties"]["summary"]["distance"]) / 1000
                    if not 0 <= km <= 6000:
                        raise ValueError
                    row.update(distance_km=round(km, 4), status="ok")
                except ProviderError as exc:
                    row["status"] = exc.code
                except (ValueError, TypeError, IndexError, KeyError):
                    row["status"] = "invalid_response"
            distances[route_id] = row
            save()
            print(route_id + ": " + str(row["distance_km"]) + " km (" + row["status"] + ")", flush=True)
            await asyncio.sleep(2)


if __name__ == "__main__":
    if sys.argv[1:] != ["--fetch"]:
        raise SystemExit("Use --fetch explicitly to collect missing official ORS distances.")
    asyncio.run(collect())
