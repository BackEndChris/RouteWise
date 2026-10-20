import asyncio
import math
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from time import monotonic
from typing import Callable

import httpx
from pydantic import ValidationError

from models import FuelPrice, FuelStation, FuelType
from providers.errors import ProviderError
from providers.http import request_json


URL = "https://creativecommons.tankerkoenig.de/json/list.php"
ATTRIBUTION = "Fuel prices: Tankerkönig (https://www.tankerkoenig.de), MTS-K data, CC BY 4.0."
SEARCH_RADIUS_KM = 5
REQUEST_INTERVAL_SECONDS = 60
CACHE_SECONDS = 300
MAX_CACHED_SEARCHES = 32


@dataclass
class StationPrices:
    station: FuelStation
    prices: dict[str, Decimal]
    is_open: bool


@dataclass
class CachedSearch:
    stations: list[StationPrices]
    retrieved_at: datetime
    expires_at: float


def normalize_station(raw: dict) -> StationPrices:
    station = FuelStation(
        id=raw["id"], name=raw["name"],
        address=" ".join(str(raw.get(field) or "") for field in ("street", "houseNumber", "postCode", "place")).strip(),
        distance_from_origin_km=raw["dist"],
    )
    prices = {}
    for fuel in ("e5", "e10", "diesel"):
        value = raw.get(fuel)
        if value is None or isinstance(value, bool):
            continue
        try:
            price = Decimal(str(value))
            if price.is_finite() and 0 < price <= 20:
                prices[fuel] = price
        except InvalidOperation:
            continue
    return StationPrices(station=station, prices=prices, is_open=raw.get("isOpen") is True)


class TankerProvider:
    """Small, per-process cache and request gate for the shared free API key."""

    def __init__(self, clock: Callable[[], float] = monotonic):
        self._clock = clock
        self._lock = asyncio.Lock()
        self._last_request: float | None = None
        self._cache: dict[tuple[float, float], CachedSearch] = {}

    async def lookup(
        self, client: httpx.AsyncClient, longitude: float, latitude: float, fuel_type: FuelType,
    ) -> FuelPrice:
        api_key = os.getenv("TANKER_API_KEY")
        if not api_key:
            raise ProviderError("tankerkoenig", "not_configured", "TANKER_API_KEY is not configured. Enter a manual fuel price instead.")

        key = (longitude, latitude)
        async with self._lock:
            now = self._clock()
            entry = self._cache.get(key)
            cached = entry is not None and entry.expires_at > now
            if not cached:
                if self._last_request is not None and now - self._last_request < REQUEST_INTERVAL_SECONDS:
                    remaining = math.ceil(REQUEST_INTERVAL_SECONDS - (now - self._last_request))
                    raise ProviderError("tankerkoenig", "rate_limited", f"Fuel lookup cooldown: try again in {remaining} seconds or enter a manual fuel price.")
                # Failed requests count too. No retries or background refreshes.
                self._last_request = now
                data = await request_json(
                    client, "tankerkoenig", "GET", URL,
                    operation="Tankerkönig station search",
                    timeout=httpx.Timeout(15, connect=5),
                    params={"lat": latitude, "lng": longitude, "rad": SEARCH_RADIUS_KM,
                            "sort": "dist", "type": "all", "apikey": api_key},
                )
                if data.get("ok") is not True:
                    raise ProviderError("tankerkoenig", "provider_error", "Tankerkönig rejected the lookup. Check your key or enter a manual fuel price.")
                if not isinstance(data.get("stations"), list):
                    raise ProviderError("tankerkoenig", "invalid_response", "Tankerkönig returned invalid station data. Enter a manual fuel price instead.")
                stations = []
                for raw in data["stations"]:
                    try:
                        stations.append(normalize_station(raw))
                    except (KeyError, TypeError, ValueError, AttributeError, ValidationError):
                        continue
                entry = CachedSearch(stations, datetime.now(timezone.utc), self._clock() + CACHE_SECONDS)
                # Bound memory; this is an on-demand cache, not a price archive.
                self._cache = {key: value for key, value in self._cache.items() if value.expires_at > self._clock()}
                if len(self._cache) >= MAX_CACHED_SEARCHES:
                    del self._cache[next(iter(self._cache))]
                self._cache[key] = entry

            candidates = [item for item in entry.stations if item.is_open and fuel_type in item.prices]
            if not candidates:
                raise ProviderError("tankerkoenig", "no_fuel_prices", "No open station with the selected fuel was found within 5 km. Automatic prices cover Germany; enter a manual price instead.")
            selected = min(candidates, key=lambda item: (item.station.distance_from_origin_km, item.station.id))
            return FuelPrice(
                price_per_liter=selected.prices[fuel_type], source="tankerkoenig",
                station=selected.station, retrieved_at=entry.retrieved_at, cached=cached,
                attribution=ATTRIBUTION,
            )
