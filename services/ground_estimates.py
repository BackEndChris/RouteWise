"""Provisional fare scenarios, not live tickets or measured market averages.

See docs/fare-estimates.md for the small source sample and parameter choices.
"""

from decimal import Decimal
from typing import Literal

from models import CostRange, GroundFareEstimate
from providers.errors import ProviderError
from providers.ors import DrivingRoute
from services.costs import money


MODEL_VERSION = "de-distance-v1-2026-10-20"
# Deliberately simple product assumptions informed by a small published sample.
# (base EUR, EUR per road km); neither is a fitted population statistic.
FARE_PRESETS = {
    "bus": (Decimal("5.00"), Decimal("0.06")),
    "train": (Decimal("10.00"), Decimal("0.12")),
}
RANGE_MULTIPLIERS = {
    "bus": (Decimal("0.65"), Decimal("1.80")),
    "train": (Decimal("0.50"), Decimal("1.80")),
}


def estimate_ground_fares(route: DrivingRoute, passengers: int) -> list[GroundFareEstimate]:
    """Use one normalized ORS route; never infer a service or travel time."""
    if route.origin_country_code not in {"DE", "DEU"} or route.destination_country_code not in {"DE", "DEU"}:
        raise ProviderError("ground_estimates", "unsupported_geography", "Train/coach estimates require both locations to be identified as German by ORS.")
    if not 100 <= route.distance_km <= 800:
        raise ProviderError("ground_estimates", "unsupported_distance", "Train/coach estimates currently cover 100-800 road km only.")
    if not 1 <= passengers <= 5:
        raise ValueError("Ground estimates support 1-5 adults.")

    options = []
    distance = Decimal(str(route.distance_km))
    for mode in ("bus", "train"):
        options.append(_estimate(mode, distance, passengers))
    return options


def _estimate(mode: Literal["bus", "train"], distance: Decimal, passengers: int) -> GroundFareEstimate:
    base, per_km = FARE_PRESETS[mode]
    low_multiplier, high_multiplier = RANGE_MULTIPLIERS[mode]
    per_person = money(base + distance * per_km)
    low = money(per_person * low_multiplier)
    high = money(per_person * high_multiplier)
    return GroundFareEstimate(
        id=f"{mode}-estimate", mode=mode,
        label="Coach fare guess" if mode == "bus" else "Intercity train fare guess",
        model_version=MODEL_VERSION,
        distance_km=float(distance),
        duration_minutes=None,
        total_cost=money(per_person * passengers),
        cost_per_person=per_person,
        passengers=passengers,
        cost_breakdown={"estimated_tickets": money(per_person * passengers)},
        estimated_total_range=CostRange(low=money(low * passengers), high=money(high * passengers)),
        estimated_per_person_range=CostRange(low=low, high=high),
        assumptions=[
            "Educated fare guess for budget planning, not a live quote, measured average or bookable offer.",
            "Supply and demand, booking lead time, departure time, holidays and other factors can affect ticket prices; actual fares may fall outside this range.",
            "The range represents pricing scenarios, not a statistical confidence interval or guaranteed minimum/maximum.",
            "Uses ORS road distance as a proxy; actual rail/coach routes and distances may differ.",
            "Service availability, timetables, transfers and journey duration have not been checked.",
            "One-way adult tickets; group discounts, discount cards, passes, local station access, reservations and optional extras are not modelled.",
            "The selected travel date does not change this model; it is not a date-specific price forecast.",
            "Based on a small German intercity sample; not a model of the cheapest regional/day-ticket combination.",
        ],
    )
