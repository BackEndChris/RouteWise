from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


Location = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
AirportCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$")]
Money = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]


class ComparisonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: Location = Field(description="Driving origin, e.g. Berlin, Germany.", examples=["Berlin, Germany"])
    end: Location = Field(description="Driving destination, e.g. Düsseldorf, Germany.", examples=["Düsseldorf, Germany"])
    origin_airport: AirportCode = Field(description="Departure airport's three-letter code.", examples=["BER"])
    destination_airport: AirportCode = Field(description="Arrival airport's three-letter code.", examples=["DUS"])
    departure_date: date = Field(description="One-way departure date in YYYY-MM-DD format; today or later (UTC).")
    passengers: int = Field(default=1, ge=1, le=5, description="Number of adults sharing the journey.")
    consumption_l_per_100km: Decimal = Field(gt=0, le=50, allow_inf_nan=False, description="Car fuel consumption in liters per 100 km.", examples=[6.5])
    fuel_price_per_liter: Decimal = Field(gt=0, le=20, allow_inf_nan=False, description="Fuel price in EUR per liter.", examples=[1.8])

    @field_validator("departure_date")
    @classmethod
    def validate_departure_date(cls, value: date) -> date:
        if value < datetime.now(timezone.utc).date():
            raise ValueError("Departure date cannot be in the past (UTC).")
        return value

    @field_validator("destination_airport")
    @classmethod
    def validate_destination_airport(cls, value: str, info) -> str:
        if value == info.data.get("origin_airport"):
            raise ValueError("Origin and destination airports must differ.")
        return value


class TravelOption(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    id: str
    mode: str
    currency: Literal["EUR"] = "EUR"
    distance_km: float | None = Field(default=None, ge=0)
    duration_minutes: int | None = Field(default=None, ge=0)
    total_cost: Money
    cost_per_person: Money
    passengers: int = Field(ge=1)
    cost_breakdown: dict[str, Money]
    assumptions: list[str] = Field(default_factory=list)


class DrivingOption(TravelOption):
    mode: Literal["car"] = "car"
    distance_km: float = Field(ge=0)
    duration_minutes: int = Field(ge=0)
    fuel_cost: Money


class FlightOption(TravelOption):
    mode: Literal["flight"] = "flight"
    ticket_cost: Money
    carrier: str | None = None
    departure_airport: AirportCode
    arrival_airport: AirportCode
    flight_duration_minutes: int | None = Field(default=None, ge=0)
    segments: int = Field(ge=1)
    stops: int = Field(ge=0)
    checked_bags: int | None = Field(default=None, ge=0)
    requires_self_transfer: bool | None = None
    observed_at: datetime | None = None


class FlightSearchResult(BaseModel):
    options: list[FlightOption]
    excluded_count: int = 0


class ProviderIssue(BaseModel):
    provider: Literal["ors", "ignav"]
    code: str
    message: str


class ProviderErrorResponse(BaseModel):
    detail: ProviderIssue


Option = Annotated[DrivingOption | FlightOption, Field(discriminator="mode")]


class ComparisonResponse(BaseModel):
    currency: Literal["EUR"] = "EUR"
    options: list[Option]
    issues: list[ProviderIssue]
    partial: bool
    ranking: Literal["estimated_total_cost"] = "estimated_total_cost"
