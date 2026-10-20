from pydantic import BaseModel


class TravelOption(BaseModel):
    mode: str
    distance_km: float
    duration_minutes: int
    total_cost: float
    cost_per_person: float


class DrivingOption(TravelOption):
    passengers: int
    fuel_cost: float