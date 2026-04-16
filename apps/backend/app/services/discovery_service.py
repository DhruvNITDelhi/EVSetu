from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.models.schemas import Charger, GeoPoint, SearchSource
from app.services.geo import haversine_distance_km


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _extract_price_per_kwh(value: str | None) -> float | None:
    if not value:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:₹|rs|inr)?\s*(?:/|per)?\s*kwh", value, re.I)
    if not match:
        return None
    return float(match.group(1))


def _city_from_address(address: str, fallback: str = "Unknown") -> str:
    if not address:
        return fallback
    parts = [part.strip() for part in address.split(",") if part.strip()]
    if len(parts) >= 2:
        return parts[-2]
    return parts[0] if parts else fallback


def _result_sort_key(charger: Charger) -> tuple:
    return (
        charger.booking_mode != "BOOKABLE",
        charger.data_origin != "live",
        charger.price_per_kwh is None,
        charger.price_per_kwh or float("inf"),
        charger.distance_km,
    )


@dataclass
class DiscoveryRunResult:
    chargers: list[Charger]
    source: SearchSource


class DiscoveryAdapter(ABC):
    id: str
    label: str

    def source(self, status: str, detail: str) -> SearchSource:
        return SearchSource(
            id=self.id,
            label=self.label,
            category="discovery",
            status=status,
            detail=detail,
        )

    def is_configured(self) -> bool:
        return True

    @abstractmethod
    def fetch(self, latitude: float, longitude: float, radius_km: float) -> list[Charger]:
        raise NotImplementedError

    def search(self, latitude: float, longitude: float, radius_km: float) -> DiscoveryRunResult:
        if not self.is_configured():
            return DiscoveryRunResult(
                chargers=[],
                source=self.source("not_configured", f"{self.label} is not configured."),
            )
        try:
            chargers = self.fetch(latitude, longitude, radius_km)
            return DiscoveryRunResult(
                chargers=chargers,
                source=self.source("active", f"{self.label} returned {len(chargers)} chargers."),
            )
        except Exception as exc:
            return DiscoveryRunResult(
                chargers=[],
                source=self.source("error", f"{self.label} failed: {str(exc)[:160]}"),
            )


class OpenChargeMapAdapter(DiscoveryAdapter):
    id = "open_charge_map"
    label = "Open Charge Map"

    def is_configured(self) -> bool:
        return bool(settings.open_charge_map_api_key)

    def fetch(self, latitude: float, longitude: float, radius_km: float) -> list[Charger]:
        response = httpx.get(
            "https://api.openchargemap.io/v3/poi/",
            params={
                "output": "json",
                "latitude": latitude,
                "longitude": longitude,
                "distance": radius_km,
                "distanceunit": "KM",
                "maxresults": 20,
                "compact": "true",
                "verbose": "false",
                "key": settings.open_charge_map_api_key,
            },
            timeout=settings.request_timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        chargers: list[Charger] = []
        for item in payload:
            address = item.get("AddressInfo") or {}
            lat = address.get("Latitude")
            lng = address.get("Longitude")
            if lat is None or lng is None:
                continue
            connections = item.get("Connections") or []
            connector_types = sorted(
                {
                    connection.get("ConnectionType", {}).get("Title")
                    for connection in connections
                    if connection.get("ConnectionType", {}).get("Title")
                }
            )
            power_candidates = [
                connection.get("PowerKW") for connection in connections if connection.get("PowerKW")
            ]
            usage_cost = item.get("UsageCost")
            status_title = (item.get("StatusType") or {}).get("Title", "").strip()
            operator_name = (item.get("OperatorInfo") or {}).get("Title") or "Open Charge Map"
            chargers.append(
                Charger(
                    id=f"ocm-{item.get('ID')}",
                    provider_id="open-charge-map",
                    provider_name=operator_name,
                    name=address.get("Title") or operator_name,
                    address=address.get("AddressLine1") or address.get("Title") or "Address unavailable",
                    city=address.get("Town") or _city_from_address(address.get("Title", "")),
                    location=GeoPoint(lat=float(lat), lng=float(lng)),
                    connector_types=connector_types,
                    power_kw=int(max(power_candidates)) if power_candidates else None,
                    price_per_kwh=_extract_price_per_kwh(usage_cost),
                    pricing_text=usage_cost,
                    availability_status=status_title.replace(" ", "_").upper() or "UNKNOWN",
                    distance_km=haversine_distance_km(latitude, longitude, float(lat), float(lng)),
                    data_origin="live",
                    booking_mode="DISCOVERY_ONLY",
                    source_id=self.id,
                    source_label=self.label,
                )
            )
        return chargers


class GooglePlacesAdapter(DiscoveryAdapter):
    id = "google_places"
    label = "Google Places"

    def is_configured(self) -> bool:
        return bool(settings.google_places_api_key)

    def fetch(self, latitude: float, longitude: float, radius_km: float) -> list[Charger]:
        response = httpx.post(
            "https://places.googleapis.com/v1/places:searchNearby",
            headers={
                "X-Goog-Api-Key": settings.google_places_api_key or "",
                "X-Goog-FieldMask": (
                    "places.id,places.displayName,places.formattedAddress,"
                    "places.location,places.evChargeOptions,places.googleMapsUri"
                ),
            },
            json={
                "includedTypes": ["electric_vehicle_charging_station"],
                "maxResultCount": 20,
                "rankPreference": "DISTANCE",
                "locationRestriction": {
                    "circle": {
                        "center": {"latitude": latitude, "longitude": longitude},
                        "radius": min(radius_km * 1000, 50000),
                    }
                },
            },
            timeout=settings.request_timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        chargers: list[Charger] = []
        for place in payload.get("places", []):
            location = place.get("location") or {}
            lat = location.get("latitude")
            lng = location.get("longitude")
            if lat is None or lng is None:
                continue
            charge_options = place.get("evChargeOptions") or {}
            connector_aggregation = charge_options.get("connectorAggregation") or []
            connector_types = sorted(
                {
                    aggregation.get("type")
                    for aggregation in connector_aggregation
                    if aggregation.get("type")
                }
            )
            power_values = [
                aggregation.get("maxChargeRateKw")
                for aggregation in connector_aggregation
                if aggregation.get("maxChargeRateKw")
            ]
            chargers.append(
                Charger(
                    id=f"gplaces-{place.get('id')}",
                    provider_id="google-places",
                    provider_name="Google Places",
                    name=(place.get("displayName") or {}).get("text") or "EV Charger",
                    address=place.get("formattedAddress") or "Address unavailable",
                    city=_city_from_address(place.get("formattedAddress", "")),
                    location=GeoPoint(lat=float(lat), lng=float(lng)),
                    connector_types=connector_types,
                    power_kw=int(max(power_values)) if power_values else None,
                    availability_status="UNKNOWN",
                    distance_km=haversine_distance_km(latitude, longitude, float(lat), float(lng)),
                    data_origin="live",
                    booking_mode="DISCOVERY_ONLY",
                    source_id=self.id,
                    source_label=self.label,
                )
            )
        return chargers


class MapplsAdapter(DiscoveryAdapter):
    id = "mappls"
    label = "Mappls"

    def is_configured(self) -> bool:
        return bool(settings.mappls_access_token)

    def fetch(self, latitude: float, longitude: float, radius_km: float) -> list[Charger]:
        response = httpx.get(
            "https://search.mappls.com/search/places/nearby/json",
            params={
                "page": 1,
                "sortBy": "dist:asc",
                "radius": int(radius_km * 1000),
                "region": settings.default_country,
                "keywords": "EV Charging Station",
                "refLocation": f"{latitude},{longitude}",
                "access_token": settings.mappls_access_token,
            },
            timeout=settings.request_timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        chargers: list[Charger] = []
        for item in payload.get("suggestedLocations", []):
            distance_meters = item.get("distance") or 0
            chargers.append(
                Charger(
                    id=f"mappls-{item.get('eLoc') or _normalize_text(item.get('placeName', 'charger'))}",
                    provider_id="mappls",
                    provider_name="Mappls",
                    name=item.get("placeName") or "EV Charger",
                    address=item.get("placeAddress") or "Address unavailable",
                    city=_city_from_address(item.get("placeAddress", "")),
                    distance_km=round(float(distance_meters) / 1000, 2) if distance_meters else 0.0,
                    data_origin="live",
                    booking_mode="DISCOVERY_ONLY",
                    source_id=self.id,
                    source_label=self.label,
                )
            )
        return chargers


class DiscoveryRegistry:
    def __init__(self) -> None:
        self.adapters: list[DiscoveryAdapter] = [
            OpenChargeMapAdapter(),
            GooglePlacesAdapter(),
            MapplsAdapter(),
        ]

    def search(self, latitude: float, longitude: float, radius_km: float) -> tuple[list[Charger], list[SearchSource]]:
        chargers: list[Charger] = []
        sources: list[SearchSource] = []
        for adapter in self.adapters:
            result = adapter.search(latitude, longitude, radius_km)
            chargers.extend(result.chargers)
            sources.append(result.source)

        deduped: dict[tuple, Charger] = {}
        for charger in sorted(chargers, key=_result_sort_key):
            key = (
                _normalize_text(charger.name),
                round(charger.location.lat, 4) if charger.location else None,
                round(charger.location.lng, 4) if charger.location else None,
                _normalize_text(charger.address),
            )
            deduped.setdefault(key, charger)

        return list(deduped.values()), sources

