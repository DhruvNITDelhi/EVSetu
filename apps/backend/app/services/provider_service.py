from __future__ import annotations

import math
from abc import ABC, abstractmethod
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException

from app.core.time import utc_now, utc_now_iso
from app.models.schemas import Charger, GeoPoint, Quote


def haversine_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius = 6371
    lat1_rad, lng1_rad, lat2_rad, lng2_rad = map(math.radians, [lat1, lng1, lat2, lng2])
    d_lat = lat2_rad - lat1_rad
    d_lng = lng2_rad - lng1_rad
    a = math.sin(d_lat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(
        d_lng / 2
    ) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(radius * c, 2)


class ProviderAdapter(ABC):
    provider_id: str
    provider_name: str

    @abstractmethod
    def search(self, latitude: float, longitude: float, radius_km: float) -> list[Charger]:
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


class MockChargeNetProvider(ProviderAdapter):
    provider_id = "mock-charge-net"
    provider_name = "Mock Charge Net"

    def __init__(self) -> None:
        self._chargers = [
            {
                "id": "charger-delhi-001",
                "name": "Connaught Place Fast Charge Hub",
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
                "id": "charger-delhi-002",
                "name": "India Gate Smart Charging Bay",
                "address": "C-Hexagon, India Gate, New Delhi",
                "city": "Delhi",
                "lat": 28.6129,
                "lng": 77.2295,
                "connector_types": ["CCS2"],
                "power_kw": 45,
                "price_per_kwh": 19.5,
                "availability_status": "AVAILABLE",
            },
            {
                "id": "charger-delhi-003",
                "name": "Aerocity Ultra Charge Point",
                "address": "Aerocity Access Road, New Delhi",
                "city": "Delhi",
                "lat": 28.5483,
                "lng": 77.1217,
                "connector_types": ["CCS2", "CHAdeMO"],
                "power_kw": 120,
                "price_per_kwh": 27.0,
                "availability_status": "BUSY",
            },
            {
                "id": "charger-gurugram-001",
                "name": "Cyber Hub Charge Deck",
                "address": "DLF Cyber Hub, Gurugram",
                "city": "Gurugram",
                "lat": 28.4959,
                "lng": 77.0891,
                "connector_types": ["Type2"],
                "power_kw": 22,
                "price_per_kwh": 16.0,
                "availability_status": "AVAILABLE",
            },
        ]

    def search(self, latitude: float, longitude: float, radius_km: float) -> list[Charger]:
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
                    availability_status=item["availability_status"],
                    distance_km=distance_km,
                )
            )
        return chargers

    def select(self, charger_id: str, estimated_units_kwh: float) -> Quote:
        charger = self._get_charger(charger_id)
        if charger.availability_status != "AVAILABLE":
            raise HTTPException(status_code=409, detail="Selected charger is currently busy.")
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
        for charger in self.search(28.6139, 77.2090, 100):
            if charger.id == charger_id:
                return charger
        raise HTTPException(status_code=404, detail=f"Charger {charger_id} was not found.")


class ProviderRegistry:
    def __init__(self) -> None:
        self.providers: list[ProviderAdapter] = [MockChargeNetProvider()]

    def all(self) -> list[ProviderAdapter]:
        return self.providers

    def find_for_charger(self, charger_id: str) -> ProviderAdapter:
        for provider in self.providers:
            try:
                provider.select(charger_id, 1)
                return provider
            except HTTPException as exc:
                if exc.status_code == 409:
                    return provider
                continue
        raise HTTPException(status_code=404, detail=f"Charger {charger_id} was not found.")
