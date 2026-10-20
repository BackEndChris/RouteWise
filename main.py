from fastapi import FastAPI, Query

from models import DrivingOption
from services.driving import get_driving_option


app = FastAPI()


@app.get("/")
def test():
    return "The thing is working."


@app.get("/driving-route", response_model=DrivingOption)
def driving_route(
    start: str,
    end: str,
    consumption_l_per_100km: float = Query(..., gt = 0),
    fuel_price_per_liter: float = Query(..., gt = 0),
    passengers: int  = Query(..., ge = 1),
):
    return get_driving_option(
        start,
        end,
        consumption_l_per_100km,
        fuel_price_per_liter,
        passengers,
    )