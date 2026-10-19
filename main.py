from fastapi import FastAPI

from models import DrivingRoute
from services.driving import get_driving_option


app = FastAPI()


@app.get("/")
def test():
    return "The thing is working."


@app.get("/driving-route", response_model=DrivingRoute)
def driving_route(
    start: str,
    end: str,
    consumption_l_per_100km: float,
    fuel_price_per_liter: float,
):
    return get_driving_option(
        start,
        end,
        consumption_l_per_100km,
        fuel_price_per_liter,
    )