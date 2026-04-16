from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException

from app.core.config import settings
from app.core.time import utc_now, utc_now_iso
from app.models.schemas import Charger, GeoPoint, Quote, SearchSource
from app.services.geo import haversine_distance_km


class TransactionalAdapter(ABC):
    provider_id: str
    provider_name: str
    source_id: str
    source_label: str

    @abstractmethod
    def discoverable_chargers(
        self, latitude: float, longitude: float, radius_km: float
    ) -> list[Charger]:
        raise NotImplementedError

    @abstractmethod
    def select(self, charger_id: str, estimated_units_kwh: float) -> Quote:
        raise NotImplementedError

    @abstractmethod
    def init_booking(self, charger_id: str, estimated_units_kwh: float) -> dict:
        raise NotImplementedError

    @abstractmethod
    def confirm_booking(self, session_id: str) -> dict:
        raise NotImplementedError

    def source(self, status: str, detail: str) -> SearchSource:
        return SearchSource(
            id=self.source_id,
            label=self.source_label,
            category="transactional",
            status=status,
            detail=detail,
        )


class DemoTransactionalProvider(TransactionalAdapter):
    provider_id = "demo-transactional-provider"
    provider_name = "Demo Transactional Provider"
    source_id = "demo_transactional_provider"
    source_label = "Demo Bookable Provider"

    def __init__(self) -> None:
        self._chargers = [
            {
                "id": "demo-charger-delhi-001",
                "name": "Demo CP Fast Charge Hub",
                "address": "Block A, Connaught Place, New Delhi",
                "city": "Delhi",
                "lat": 28.6315,
                "lng": 77.2167,
                "connector_types": ["CCS2", "Type2"],
                "power_kw": 60,
                "price_per_kwh": 22.0,
                "availability_status": "AVAILABLE",
            },
            {
                "id": "demo-charger-delhi-002",
                "name": "Demo India Gate Smart Charging Bay",
                "address": "C-Hexagon, India Gate, New Delhi",
                "city": "Delhi",
                "lat": 28.6129,
                "lng": 77.2295,
                "connector_types": ["CCS2"],
                "power_kw": 45,
                "price_per_kwh": 19.5,
                "availability_status": "AVAILABLE",
            },
        ]

    def discoverable_chargers(
        self, latitude: float, longitude: float, radius_km: float
    ) -> list[Charger]:
        chargers: list[Charger] = []
        for item in self._chargers:
            distance_km = haversine_distance_km(latitude, longitude, item["lat"], item["lng"])
            if distance_km > radius_km:
                continue
            chargers.append(
                Charger(
                    id=item["id"],
                    provider_id=self.provider_id,
                    provider_name=self.provider_name,
                    name=item["name"],
                    address=item["address"],
                    city=item["city"],
                    location=GeoPoint(lat=item["lat"], lng=item["lng"]),
                    connector_types=item["connector_types"],
                    power_kw=item["power_kw"],
                    price_per_kwh=item["price_per_kwh"],
                    pricing_text=f"Rs {item['price_per_kwh']}/kWh",
                    availability_status=item["availability_status"],
                    distance_km=distance_km,
                    data_origin="demo",
                    booking_mode="BOOKABLE",
                    source_id=self.source_id,
                    source_label=self.source_label,
                )
            )
        return chargers

    def select(self, charger_id: str, estimated_units_kwh: float) -> Quote:
        charger = self._get_charger(charger_id)
        if charger.availability_status != "AVAILABLE":
            raise HTTPException(status_code=409, detail="Selected charger is currently busy.")
        if charger.price_per_kwh is None:
            raise HTTPException(status_code=409, detail="Selected charger has no price configured.")
        estimated_amount = round(charger.price_per_kwh * estimated_units_kwh, 2)
        return Quote(
            quote_id=f"quote-{uuid4().hex[:10]}",
            charger=charger,
            estimated_units_kwh=estimated_units_kwh,
            estimated_amount=estimated_amount,
        )

    def init_booking(self, charger_id: str, estimated_units_kwh: float) -> dict:
        quote = self.select(charger_id, estimated_units_kwh)
        hold_expires_at = (utc_now() + timedelta(minutes=10)).isoformat()
        return {
            "quote": quote.model_dump(),
            "hold_expires_at": hold_expires_at,
            "provider_booking_reference": f"hold-{uuid4().hex[:10]}",
        }

    def confirm_booking(self, session_id: str) -> dict:
        return {
            "provider_booking_reference": f"book-{uuid4().hex[:10]}",
            "session_id": session_id,
            "confirmed_at": utc_now_iso(),
        }

    def _get_charger(self, charger_id: str) -> Charger:
        for charger in self.discoverable_chargers(28.6139, 77.2090, 100):
            if charger.id == charger_id:
                return charger
        raise HTTPException(status_code=404, detail=f"Charger {charger_id} was not found.")


class TransactionalProviderRegistry:
    def __init__(self) -> None:
        self.providers: list[TransactionalAdapter] = []
        if settings.enable_demo_transactional_provider:
            self.providers.append(DemoTransactionalProvider())

    def discovery_sources(self) -> list[SearchSource]:
        if self.providers:
            return [
                provider.source("active", f"{provider.source_label} is enabled for bookable demo flows.")
                for provider in self.providers
            ]
        return [
            SearchSource(
                id="demo_transactional_provider",
                label="Demo Bookable Provider",
                category="transactional",
                status="disabled",
                detail="No transactional provider is enabled yet.",
            )
        ]

    def discoverable_chargers(
        self, latitude: float, longitude: float, radius_km: float
    ) -> list[Charger]:
        chargers: list[Charger] = []
        for provider in self.providers:
            chargers.extend(provider.discoverable_chargers(latitude, longitude, radius_km))
        return chargers

    def find_for_charger(self, charger_id: str) -> TransactionalAdapter:
        for provider in self.providers:
            try:
                provider.select(charger_id, 1)
                return provider
            except HTTPException as exc:
                if exc.status_code == 409:
                    return provider
                continue
        raise HTTPException(
            status_code=409,
            detail=(
                f"Charger {charger_id} is discovery-only right now. "
                "A live transactional provider is required for booking."
            ),
        )

