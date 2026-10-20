from decimal import Decimal

import httpx

from models import DrivingOption, FuelPrice, FuelType, VehicleType
from providers.errors import ProviderError
from providers.ors import DrivingRoute, get_driving_route
from providers.tankerkoenig import TankerProvider
from services.costs import money


# Product assumptions, not measured fleet averages; users can override them.
CONSUMPTION_PRESETS = {"car": Decimal("7.0"), "van": Decimal("10.0")}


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
    consumption_l_per_100km: Decimal | float | None,
    fuel_price_per_liter: Decimal | float | None,
    passengers: int,
    vehicle_type: VehicleType = "car",
    fuel_type: FuelType = "e10",
    fuel_provider: TankerProvider | None = None,
    route: DrivingRoute | None = None,
) -> DrivingOption:
    if route is None:
        route = await get_driving_route(client, start, end)
    consumption = Decimal(str(consumption_l_per_100km)) if consumption_l_per_100km is not None else CONSUMPTION_PRESETS[vehicle_type]
    if fuel_price_per_liter is not None:
        fuel_price = FuelPrice(price_per_liter=Decimal(str(fuel_price_per_liter)), source="manual")
    else:
        if fuel_provider is None:
            raise ProviderError("tankerkoenig", "not_configured", "Automatic fuel lookup is unavailable. Enter a manual fuel price instead.")
        longitude, latitude = route.origin_coordinates
        fuel_price = await fuel_provider.lookup(client, longitude, latitude, fuel_type)
    fuel_cost = calculate_fuel_cost(route.distance_km, consumption, fuel_price.price_per_liter)
    return DrivingOption(
        id="driving",
        distance_km=round(route.distance_km, 1),
        duration_minutes=route.duration_minutes,
        total_cost=fuel_cost,
        cost_per_person=money(fuel_cost / passengers),
        passengers=passengers,
        fuel_cost=fuel_cost,
        vehicle_type=vehicle_type,
        fuel_type=fuel_type,
        consumption_l_per_100km=consumption,
        consumption_source="manual" if consumption_l_per_100km is not None else "preset",
        fuel_price=fuel_price,
        cost_breakdown={"fuel": fuel_cost},
        assumptions=[
            f"Fuel-only estimate using {consumption} L/100 km and {fuel_price.price_per_liter} EUR/liter ({fuel_price.source}).",
            "Vehicle presets are broad assumptions, not manufacturer ratings or measured averages.",
            "Tolls, parking, vehicle wear and driving breaks are excluded.",
            "Fuel consumption and price are estimates, not forecasts for the travel date.",
            "Driving locations and selected airports must represent the same intended journey.",
        ],
    )
