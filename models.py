from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


Location = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
AirportCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$")]
Money = Annotated[Decimal, Field(ge=0, allow_inf_nan=False)]
Consumption = Annotated[Decimal, Field(gt=0, le=50, allow_inf_nan=False)]
FuelPriceValue = Annotated[Decimal, Field(gt=0, le=20, allow_inf_nan=False)]
VehicleType = Literal["car", "van"]
FuelType = Literal["e5", "e10", "diesel"]


class DrivingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: Location = Field(description="Driving origin, e.g. Berlin, Germany.", examples=["Berlin, Germany"])
    end: Location = Field(description="Driving destination, e.g. Düsseldorf, Germany.", examples=["Düsseldorf, Germany"])
    passengers: int = Field(default=1, ge=1, le=5, description="Number of adults sharing the journey.")
    vehicle_type: VehicleType = Field(default="car", description="Consumption preset: car 7, passenger van 10 L/100 km. These are estimates, not measured averages.")
    fuel_type: FuelType = Field(default="e10", description="Fuel to price. Automatic lookup uses the nearest open station with this fuel within 5 km of the origin (Germany).")
    consumption_l_per_100km: Consumption | None = Field(default=None, description="Optional: I know my consumption. Leave blank to use the vehicle preset (L/100 km).")
    fuel_price_per_liter: FuelPriceValue | None = Field(default=None, description="Optional manual price in EUR/liter. Leave blank for automatic Tankerkönig lookup; enter a value to skip it.")


class ComparisonRequest(DrivingRequest):
    include_ground_estimates: bool = Field(default=True, description="Include educated train/coach fare guesses for German journeys of 100-800 road km. These are not quotes or confirmed services.")
    origin_airport: AirportCode = Field(description="Departure airport's three-letter code.", examples=["BER"])
    destination_airport: AirportCode = Field(description="Arrival airport's three-letter code.", examples=["DUS"])
    departure_date: date = Field(description="One-way departure date in YYYY-MM-DD format; today or later (UTC).")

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


class FuelStation(BaseModel):
    id: str
    name: str
    address: str
    distance_from_origin_km: float = Field(ge=0, le=5, allow_inf_nan=False)


class FuelPrice(BaseModel):
    price_per_liter: FuelPriceValue
    currency: Literal["EUR"] = "EUR"
    source: Literal["manual", "tankerkoenig"]
    station: FuelStation | None = None
    retrieved_at: datetime | None = None
    cached: bool = False
    attribution: str | None = None


class DrivingOption(TravelOption):
    mode: Literal["car"] = "car"
    price_basis: Literal["fuel_estimate"] = "fuel_estimate"
    distance_km: float = Field(ge=0)
    duration_minutes: int = Field(ge=0)
    fuel_cost: Money
    vehicle_type: VehicleType
    fuel_type: FuelType
    consumption_l_per_100km: Consumption
    consumption_source: Literal["preset", "manual"]
    fuel_price: FuelPrice


class FlightOption(TravelOption):
    mode: Literal["flight"] = "flight"
    price_basis: Literal["provider_quote"] = "provider_quote"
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


class CostRange(BaseModel):
    low: Money
    high: Money


class GroundFareEstimate(TravelOption):
    mode: Literal["train", "bus"]
    price_basis: Literal["distance_estimate"] = "distance_estimate"
    label: str
    model_version: str
    distance_basis: Literal["ors_road_distance"] = "ors_road_distance"
    service_availability: Literal["not_checked"] = "not_checked"
    estimated_total_range: CostRange
    estimated_per_person_range: CostRange


class FlightSearchResult(BaseModel):
    options: list[FlightOption]
    excluded_count: int = 0


class ProviderIssue(BaseModel):
    provider: Literal["ors", "ignav", "tankerkoenig", "ground_estimates"]
    code: str
    message: str


class ProviderErrorResponse(BaseModel):
    detail: ProviderIssue


Option = Annotated[DrivingOption | FlightOption | GroundFareEstimate, Field(discriminator="mode")]


class ComparisonResponse(BaseModel):
    currency: Literal["EUR"] = "EUR"
    options: list[Option]
    issues: list[ProviderIssue]
    partial: bool
    ranking: Literal["estimated_total_cost"] = "estimated_total_cost"
    ranking_note: str = "Sorted by estimated group total, mixing flight quotes, fuel costs and any modelled fares. This does not identify the cheapest available ticket."
