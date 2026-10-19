from pydantic import BaseModel


class DrivingRoute(BaseModel):
    distance_km: float
    duration_hours: int
    duration_minutes: int