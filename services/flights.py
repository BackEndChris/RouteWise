import httpx

from models import ComparisonRequest, FlightSearchResult
from providers.ignav import search_flights
from services.costs import money


async def get_flight_options(client: httpx.AsyncClient, request: ComparisonRequest) -> FlightSearchResult:
    result = await search_flights(
        client, request.origin_airport, request.destination_airport,
        request.departure_date, request.passengers,
    )
    for option in result.options:
        option.ticket_cost = money(option.ticket_cost)
        option.total_cost = option.ticket_cost
        option.cost_per_person = money(option.total_cost / request.passengers)
        option.cost_breakdown = {"tickets": option.ticket_cost}
        option.assumptions = [
            "One-way economy quote for the requested adult group; confirm fare at booking.",
            "Airport transport costs and time, check-in and security waiting time are excluded.",
            "Additional baggage, seat selection and other unquoted charges are excluded.",
            "A self-transfer filter is requested, but a protected through-ticket is not guaranteed.",
        ]
    return result
