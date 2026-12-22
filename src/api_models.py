"""Strict HTTP input and output contracts for the four Part F endpoints."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Score = Annotated[float, Field(ge=0, le=1)]
Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
SessionID = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Order(Payload):
    order_id: str = Field(pattern=r"^ORD[0-9]{6}$")
    customer_id: str = Field(pattern=r"^C[0-9]{4}$")
    order_date: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    order_hour: int = Field(ge=0, le=23)
    city: str = Field(min_length=1, max_length=80, pattern=r"\S")
    city_tier: Literal["Metro", "Tier-2"]
    cuisine_category: Literal["North Indian", "South Indian", "Biryani", "Fast Food", "Desserts", "Chinese"]
    membership_level: Literal["Basic", "Silver", "Gold"]
    payment_mode: Literal["UPI", "Card", "Cash on Delivery", "Wallet"]
    weather: Literal["Clear", "Rain"]
    items_count: int = Field(gt=0)
    order_value_inr: float = Field(gt=0)
    delivery_distance_km: float = Field(ge=0)
    promised_eta_min: int = Field(gt=0)
    actual_delivery_min: int = Field(ge=0)
    restaurant_rating: float = Field(ge=0, le=5)
    customer_age: float = Field(gt=0, le=120)
    customer_tenure_days: int = Field(ge=0)
    orders_last_90d: int = Field(ge=0)
    avg_order_value_inr: float = Field(ge=0)
    is_high_value_order: int = Field(ge=0, le=1)

    @field_validator("order_date")
    @classmethod
    def valid_date(cls, value: str) -> str:
        date.fromisoformat(value)
        return value


class Ticket(Payload):
    text: Message


class Question(Payload):
    message: Message
    session_id: SessionID


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    api_version: str
    model_version: str | None
    ticket_classifier: bool
    policy_retrieval: bool
    agent: bool


class Risk(BaseModel):
    order_id: str
    probability: Score
    threshold: Score
    classification: Literal["high", "below_threshold"]
    model_version: str
    human_review: bool


class Classification(BaseModel):
    category: str
    confidence: Score
    human_review: bool


class Event(BaseModel):
    thought: str
    action: str
    action_input: dict
    observation: dict


class Reply(BaseModel):
    answer: str
    session_id: SessionID
    trace: list[Event]
    observations: list[dict]


class Error(BaseModel):
    error: str
    message: str
    request_id: str
    fields: list[str]
