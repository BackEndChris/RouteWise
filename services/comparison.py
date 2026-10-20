import asyncio

import httpx

from models import ComparisonRequest, ComparisonResponse, ProviderIssue
from providers.errors import ProviderError
from providers.ors import get_driving_route
from providers.tankerkoenig import TankerProvider
from services.driving import get_driving_option
from services.flights import get_flight_options
from services.ground_estimates import estimate_ground_fares


async def get_ground_options(client: httpx.AsyncClient, request: ComparisonRequest, fuel_provider: TankerProvider | None):
    options, issues = [], []
    try:
        route = await get_driving_route(client, request.start, request.end)
    except ProviderError as exc:
        return options, [ProviderIssue(provider=exc.provider, code=exc.code, message=exc.message)]

    if request.include_ground_estimates:
        try:
            options.extend(estimate_ground_fares(route, request.passengers))
        except ProviderError as exc:
            issues.append(ProviderIssue(provider=exc.provider, code=exc.code, message=exc.message))
    try:
        options.append(await get_driving_option(
            client, request.start, request.end, request.consumption_l_per_100km,
            request.fuel_price_per_liter, request.passengers,
            vehicle_type=request.vehicle_type, fuel_type=request.fuel_type,
            fuel_provider=fuel_provider, route=route,
        ))
    except ProviderError as exc:
        issues.append(ProviderIssue(provider=exc.provider, code=exc.code, message=exc.message))
    return options, issues


async def compare_travel(client: httpx.AsyncClient, request: ComparisonRequest, fuel_provider: TankerProvider | None = None) -> ComparisonResponse:
    # Await both providers even if one fails, so the other can still contribute.
    ground, flights = await asyncio.gather(
        get_ground_options(client, request, fuel_provider),
        get_flight_options(client, request),
        return_exceptions=True,
    )
    options = []
    issues = []
    for result in (ground, flights):
        if isinstance(result, ProviderError):
            issues.append(ProviderIssue(provider=result.provider, code=result.code, message=result.message))
        elif isinstance(result, BaseException):
            # Programming bugs must not be disguised as provider outages.
            raise result

    options.extend(ground[0])
    issues.extend(ground[1])
    if not isinstance(flights, ProviderError):
        options.extend(flights.options)
        if flights.excluded_count:
            issues.append(ProviderIssue(
                provider="ignav", code="excluded_fares",
                message=f"Excluded {flights.excluded_count} malformed, unverified, non-EUR or unsupported fare(s).",
            ))
        if not flights.options:
            issues.append(ProviderIssue(
                provider="ignav", code="no_results", message="No usable verified EUR flights were found.",
            ))

    options.sort(key=lambda option: option.total_cost)
    return ComparisonResponse(options=options, issues=issues, partial=bool(issues))
