import os
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import httpx
from pydantic import ValidationError

from models import FlightOption, FlightSearchResult
from providers.errors import ProviderError
from providers.http import request_json


URL = "https://ignav.com/api/fares/one-way"


def normalize_itinerary(itinerary: dict, passengers: int, observed_at: datetime | None) -> FlightOption:
    price = itinerary["price"]
    if price["currency"] != "EUR" or price["status"] != "verified":
        raise ValueError("Only verified EUR fares can be compared.")
    amount = Decimal(str(price["amount"]))
    if not amount.is_finite() or not 0 < amount <= Decimal("1000000000"):
        raise ValueError("A fare must be a positive, finite, plausible amount.")
    if itinerary.get("requires_self_transfer") is True:
        raise ValueError("Self-transfer itineraries are excluded.")

    outbound = itinerary["outbound"]
    segments = outbound["segments"]
    if not isinstance(segments, list) or not segments:
        raise ValueError("An itinerary must contain flight segments.")
    bags = itinerary.get("bags") or {}
    return FlightOption(
        id=f"flight:{itinerary['ignav_id']}",
        total_cost=amount,
        ticket_cost=amount,
        cost_per_person=amount / passengers,
        passengers=passengers,
        cost_breakdown={"tickets": amount},
        carrier=outbound.get("carrier"),
        departure_airport=segments[0]["departure_airport"],
        arrival_airport=segments[-1]["arrival_airport"],
        duration_minutes=outbound.get("duration_minutes"),
        flight_duration_minutes=outbound.get("duration_minutes"),
        segments=len(segments),
        stops=len(segments) - 1,
        checked_bags=bags.get("checked"),
        requires_self_transfer=itinerary.get("requires_self_transfer"),
        observed_at=observed_at,
    )


async def search_flights(
    client: httpx.AsyncClient,
    origin: str,
    destination: str,
    departure_date: date,
    passengers: int,
) -> FlightSearchResult:
    api_key = os.getenv("IGNAV_API_KEY")
    if not api_key:
        raise ProviderError("ignav", "not_configured", "IGNAV_API_KEY is not configured.")

    data = await request_json(
        client, "ignav", "POST", URL,
        headers={"X-Api-Key": api_key},
        json={
            "origin": origin,
            "destination": destination,
            "departure_date": departure_date.isoformat(),
            "adults": passengers,
            "market": "DE",
            "cabin_class": "economy",
            "allow_self_transfer": False,
        },
    )
    itineraries = data.get("itineraries")
    if not isinstance(itineraries, list):
        raise ProviderError("ignav", "invalid_response", "The flight provider returned invalid itinerary data.")

    options = []
    excluded_count = 0
    for itinerary in itineraries:
        try:
            option = normalize_itinerary(itinerary, passengers, data.get("observed_at"))
            if option.departure_airport != origin or option.arrival_airport != destination:
                raise ValueError("The itinerary must match the selected airports.")
            options.append(option)
        except (KeyError, IndexError, TypeError, ValueError, InvalidOperation, ValidationError, AttributeError):
            # A bad itinerary must not discard the other usable fares.
            excluded_count += 1
    return FlightSearchResult(options=options, excluded_count=excluded_count)
