from providers.ors import get_driving_route

def calculate_fuel_cost(
    distance_km: float,
    consumption_l_per_100km: float,
    fuel_price_per_liter: float,
):
    liters_used = distance_km / 100 * consumption_l_per_100km
    total_cost = liters_used * fuel_price_per_liter

    return round(total_cost, 2)

def get_driving_option(
    start: str,
    end: str,
    consumption_l_per_100km: float,
    fuel_price_per_liter: float,
):
    route = get_driving_route(start, end)

    fuel_cost = calculate_fuel_cost(
        distance_km=route["distance_km"],
        consumption_l_per_100km=consumption_l_per_100km,
        fuel_price_per_liter=fuel_price_per_liter,
    )

    return {
        "distance_km": route["distance_km"],
        "duration_hours": route["duration_hours"],
        "duration_minutes": route["duration_minutes"],
        "fuel_cost": fuel_cost,
    }