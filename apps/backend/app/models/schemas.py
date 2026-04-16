from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.core.time import utc_now


SortBy = Literal["nearest", "cheapest"]
SessionStatus = Literal[
    "QUOTE_READY",
    "INITIATED",
    "PAYMENT_PENDING",
    "CONFIRMED",
    "FAILED",
    "COMPLETED",
]
PaymentStatus = Literal["PENDING", "SUCCESS", "FAILED"]
DataOrigin = Literal["live", "demo"]
BookingMode = Literal["BOOKABLE", "DISCOVERY_ONLY"]
SourceCategory = Literal["discovery", "transactional"]
SourceStatus = Literal["active", "disabled", "not_configured", "error"]


class GeoPoint(BaseModel):
    lat: float
    lng: float


class Charger(BaseModel):
    id: str
    provider_id: str
    provider_name: str
    name: str
    address: str
    city: str
    location: GeoPoint | None = None
    connector_types: list[str] = Field(default_factory=list)
    power_kw: int | None = None
    price_per_kwh: float | None = None
    pricing_text: str | None = None
    currency: str = "INR"
    availability_status: str = "UNKNOWN"
    distance_km: float
    data_origin: DataOrigin
    booking_mode: BookingMode
    source_id: str
    source_label: str


class SearchSource(BaseModel):
    id: str
    label: str
    category: SourceCategory
    status: SourceStatus
    detail: str


class SearchRequest(BaseModel):
    user_id: str = "user-demo"
    latitude: float
    longitude: float
    radius_km: float = 12.0
    sort_by: SortBy = "nearest"


class SearchResponse(BaseModel):
    transaction_id: str
    cached: bool
    sources: list[SearchSource]
    results: list[Charger]


class SelectRequest(BaseModel):
    user_id: str = "user-demo"
    charger_id: str
    estimated_units_kwh: float = 20.0


class Quote(BaseModel):
    quote_id: str
    charger: Charger
    estimated_units_kwh: float
    estimated_amount: float
    currency: str = "INR"
    hold_ttl_seconds: int = 600


class InitRequest(BaseModel):
    user_id: str = "user-demo"
    charger_id: str
    estimated_units_kwh: float = 20.0


class BookingSession(BaseModel):
    session_id: str
    user_id: str
    charger_id: str
    provider_id: str
    status: SessionStatus
    amount: float
    hold_expires_at: str | None = None
    protocol_transaction_id: str
    quote_id: str
    payload: dict[str, Any]
    created_at: str
    updated_at: str


class InitResponse(BaseModel):
    session: BookingSession
    upi_intent_url: str


class ConfirmRequest(BaseModel):
    session_id: str
    payment_reference: str
    payment_method: str = "upi_intent"


class TransactionRecord(BaseModel):
    transaction_id: str
    session_id: str
    payment_status: PaymentStatus
    payment_method: str
    amount: float
    provider_reference: str | None = None
    created_at: str


class ConfirmResponse(BaseModel):
    session: BookingSession
    transaction: TransactionRecord


class BookingHistoryResponse(BaseModel):
    items: list[BookingSession]


class BecknContext(BaseModel):
    domain: str = "energy"
    action: str
    country: str = "IND"
    city: str = "std:011"
    core_version: str = "1.1.0"
    bap_id: str = "ev-bap.local"
    bap_uri: str = "http://127.0.0.1:8000"
    transaction_id: str
    message_id: str
    timestamp: datetime = Field(default_factory=utc_now)


class BecknSearchIntent(BaseModel):
    location: dict[str, str]


class BecknSearchMessage(BaseModel):
    intent: BecknSearchIntent


class BecknSearchRequest(BaseModel):
    context: BecknContext
    message: BecknSearchMessage


class BecknSelectItem(BaseModel):
    id: str


class BecknSelectOrder(BaseModel):
    item: BecknSelectItem
    units_kwh: float = 20.0


class BecknSelectMessage(BaseModel):
    order: BecknSelectOrder


class BecknSelectRequest(BaseModel):
    context: BecknContext
    message: BecknSelectMessage


class BecknInitMessage(BaseModel):
    order: BecknSelectOrder
    customer: dict[str, str]


class BecknInitRequest(BaseModel):
    context: BecknContext
    message: BecknInitMessage


class BecknConfirmPayment(BaseModel):
    reference: str
    method: str = "upi_intent"


class BecknConfirmOrder(BaseModel):
    id: str
    payment: BecknConfirmPayment


class BecknConfirmMessage(BaseModel):
    order: BecknConfirmOrder


class BecknConfirmRequest(BaseModel):
    context: BecknContext
    message: BecknConfirmMessage
