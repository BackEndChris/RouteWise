from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Annotated

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response

from models import ComparisonRequest, ComparisonResponse, DrivingOption, Location, ProviderErrorResponse
from providers.errors import ProviderError
from services.comparison import compare_travel
from services.driving import get_driving_option


load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0)) as client:
        app.state.http_client = client
        yield


app = FastAPI(title="RouteWise", description="Compare one-way flight quotes with estimated driving fuel costs in EUR.", lifespan=lifespan)


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


HttpClient = Annotated[httpx.AsyncClient, Depends(get_http_client)]


@app.get("/")
async def health():
    return {"status": "ok", "application": "RouteWise"}


@app.post("/compare", response_model=ComparisonResponse, responses={503: {"model": ComparisonResponse}})
async def compare(request: Annotated[ComparisonRequest, Query()], response: Response, client: HttpClient):
    result = await compare_travel(client, request)
    if not result.options:
        response.status_code = 503
    return result


@app.get(
    "/driving-route",
    response_model=DrivingOption,
    responses={404: {"model": ProviderErrorResponse}, 503: {"model": ProviderErrorResponse}},
)
async def driving_route(
    start: Location,
    end: Location,
    client: HttpClient,
    consumption_l_per_100km: Decimal = Query(..., gt=0, le=50, allow_inf_nan=False),
    fuel_price_per_liter: Decimal = Query(..., gt=0, le=20, allow_inf_nan=False),
    passengers: int = Query(..., ge=1, le=5),
):
    try:
        return await get_driving_option(client, start, end, consumption_l_per_100km, fuel_price_per_liter, passengers)
    except ProviderError as exc:
        status = 404 if exc.code in {"location_not_found", "no_results"} else 503
        raise HTTPException(status_code=status, detail={"provider": exc.provider, "code": exc.code, "message": exc.message}) from None
