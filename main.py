from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response

from models import ComparisonRequest, ComparisonResponse, DrivingOption, DrivingRequest, ProviderErrorResponse
from providers.errors import ProviderError
from providers.tankerkoenig import TankerProvider
from services.comparison import compare_travel
from services.driving import get_driving_option


load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0)) as client:
        app.state.http_client = client
        app.state.fuel_provider = TankerProvider()
        yield


app = FastAPI(title="RouteWise", description="Compare flight quotes, driving fuel costs and educated train/coach fare guesses in EUR. Modelled fares are not available tickets; supply, demand and other factors affect prices.", lifespan=lifespan)


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


HttpClient = Annotated[httpx.AsyncClient, Depends(get_http_client)]


def get_fuel_provider(request: Request) -> TankerProvider:
    return request.app.state.fuel_provider


FuelProvider = Annotated[TankerProvider, Depends(get_fuel_provider)]


@app.get("/")
async def health():
    return {"status": "ok", "application": "RouteWise"}


@app.post("/compare", response_model=ComparisonResponse, responses={503: {"model": ComparisonResponse}})
async def compare(request: Annotated[ComparisonRequest, Query()], response: Response, client: HttpClient, fuel_provider: FuelProvider):
    result = await compare_travel(client, request, fuel_provider)
    if not result.options:
        response.status_code = 503
    return result


@app.get(
    "/driving-route",
    response_model=DrivingOption,
    responses={404: {"model": ProviderErrorResponse}, 503: {"model": ProviderErrorResponse}},
)
async def driving_route(
    request: Annotated[DrivingRequest, Query()],
    client: HttpClient,
    fuel_provider: FuelProvider,
):
    try:
        return await get_driving_option(
            client, request.start, request.end, request.consumption_l_per_100km,
            request.fuel_price_per_liter, request.passengers,
            vehicle_type=request.vehicle_type, fuel_type=request.fuel_type, fuel_provider=fuel_provider,
        )
    except ProviderError as exc:
        status = 404 if exc.code in {"location_not_found", "no_results"} else 503
        raise HTTPException(status_code=status, detail={"provider": exc.provider, "code": exc.code, "message": exc.message}) from None
