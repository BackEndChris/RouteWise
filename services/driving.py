from decimal import Decimal

import httpx

from models import DrivingOption
from providers.ors import get_driving_route
from services.costs import money


def calculate_fuel_cost(
    distance_km: float,
    consumption_l_per_100km: Decimal | float,
    fuel_price_per_liter: Decimal | float,
) -> Decimal:
    liters_used = Decimal(str(distance_km)) / 100 * Decimal(str(consumption_l_per_100km))
    return money(liters_used * Decimal(str(fuel_price_per_liter)))


async def get_driving_option(
    client: httpx.AsyncClient,
    start: str,
    end: str,
    consumption_l_per_100km: Decimal | float,
    fuel_price_per_liter: Decimal | float,
    passengers: int,
) -> DrivingOption:
    route = await get_driving_route(client, start, end)
    fuel_cost = calculate_fuel_cost(route.distance_km, consumption_l_per_100km, fuel_price_per_liter)
    return DrivingOption(
        id="driving",
        distance_km=round(route.distance_km, 1),
        duration_minutes=route.duration_minutes,
        total_cost=fuel_cost,
        cost_per_person=money(fuel_cost / passengers),
        passengers=passengers,
        fuel_cost=fuel_cost,
        cost_breakdown={"fuel": fuel_cost},
        assumptions=[
            "Fuel-only estimate using the supplied consumption and EUR/liter price.",
            "Tolls, parking, vehicle wear and driving breaks are excluded.",
            "Fuel consumption and price are estimates, not forecasts for the travel date.",
            "Driving locations and selected airports must represent the same intended journey.",
        ],
    )
