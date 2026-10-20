import asyncio

import httpx

from models import ComparisonRequest, ComparisonResponse, ProviderIssue
from providers.errors import ProviderError
from services.driving import get_driving_option
from services.flights import get_flight_options


async def compare_travel(client: httpx.AsyncClient, request: ComparisonRequest) -> ComparisonResponse:
    # Await both providers even if one fails, so the other can still contribute.
    driving, flights = await asyncio.gather(
        get_driving_option(
            client, request.start, request.end, request.consumption_l_per_100km,
            request.fuel_price_per_liter, request.passengers,
        ),
        get_flight_options(client, request),
        return_exceptions=True,
    )
    options = []
    issues = []
    for result in (driving, flights):
        if isinstance(result, ProviderError):
            issues.append(ProviderIssue(provider=result.provider, code=result.code, message=result.message))
        elif isinstance(result, BaseException):
            # Programming bugs must not be disguised as provider outages.
            raise result

    if not isinstance(driving, ProviderError):
        options.append(driving)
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
