from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException

from app.core.config import settings
from app.core.time import utc_now
from app.models.schemas import (
    BecknConfirmRequest,
    BecknInitRequest,
    BecknSearchRequest,
    BecknSelectRequest,
    BookingHistoryResponse,
    ConfirmRequest,
    ConfirmResponse,
    InitRequest,
    InitResponse,
    Quote,
    SearchRequest,
    SearchResponse,
    SelectRequest,
)
from app.repositories.session_repository import SessionRepository
from app.services.cache_service import TTLCache
from app.services.discovery_service import DiscoveryRegistry
from app.services.provider_service import TransactionalProviderRegistry


class BookingOrchestrator:
    def __init__(self) -> None:
        self.cache = TTLCache()
        self.discovery_registry = DiscoveryRegistry()
        self.transactional_registry = TransactionalProviderRegistry()
        self.repository = SessionRepository()

    def search(self, request: SearchRequest) -> SearchResponse:
        cache_key = f"{request.latitude}:{request.longitude}:{request.radius_km}:{request.sort_by}"
        cached_payload = self.cache.get(cache_key)
        if cached_payload is not None:
            return SearchResponse(
                transaction_id=cached_payload["transaction_id"],
                cached=True,
                sources=cached_payload["sources"],
                results=cached_payload["results"],
            )

        live_results, live_sources = self.discovery_registry.search(
            request.latitude, request.longitude, request.radius_km
        )
        bookable_results = self.transactional_registry.discoverable_chargers(
            request.latitude, request.longitude, request.radius_km
        )
        results = [*bookable_results, *live_results]
        sources = [*self.transactional_registry.discovery_sources(), *live_sources]

        if request.sort_by == "cheapest":
            results.sort(
                key=lambda charger: (
                    charger.price_per_kwh is None,
                    charger.price_per_kwh or float("inf"),
                    charger.distance_km,
                )
            )
        else:
            results.sort(
                key=lambda charger: (
                    charger.distance_km,
                    charger.price_per_kwh is None,
                    charger.price_per_kwh or float("inf"),
                )
            )

        transaction_id = f"txn-{uuid4().hex[:12]}"
        payload = {"transaction_id": transaction_id, "results": results, "sources": sources}
        self.cache.set(cache_key, payload, settings.cache_ttl_seconds)
        self.repository.save_search_snapshot(
            cache_key=cache_key,
            payload={
                "transaction_id": transaction_id,
                "sources": [source.model_dump() for source in sources],
                "results": [charger.model_dump() for charger in results],
            },
            expires_at=(utc_now() + timedelta(seconds=settings.cache_ttl_seconds)).isoformat(),
        )
        return SearchResponse(
            transaction_id=transaction_id,
            cached=False,
            sources=sources,
            results=results,
        )

    def select(self, request: SelectRequest) -> Quote:
        provider = self.transactional_registry.find_for_charger(request.charger_id)
        return provider.select(request.charger_id, request.estimated_units_kwh)

    def init(self, request: InitRequest) -> InitResponse:
        self.repository.ensure_user(request.user_id)
        provider = self.transactional_registry.find_for_charger(request.charger_id)
        init_payload = provider.init_booking(request.charger_id, request.estimated_units_kwh)
        quote = Quote.model_validate(init_payload["quote"])
        protocol_transaction_id = f"beckn-{uuid4().hex[:12]}"
        session = self.repository.create_session(
            user_id=request.user_id,
            charger_id=request.charger_id,
            provider_id=quote.charger.provider_id,
            status="INITIATED",
            amount=quote.estimated_amount,
            hold_expires_at=init_payload["hold_expires_at"],
            protocol_transaction_id=protocol_transaction_id,
            quote_id=quote.quote_id,
            payload=init_payload,
        )
        upi_intent_url = (
            "upi://pay?"
            f"pa=ev@aggregator&pn=EV%20Aggregator&tr={session.session_id}&am={quote.estimated_amount}"
            "&cu=INR"
        )
        self.repository.save_protocol_message(
            beckn_transaction_id=protocol_transaction_id,
            action="init",
            direction="outbound",
            provider_id=quote.charger.provider_id,
            payload=init_payload,
            session_id=session.session_id,
        )
        return InitResponse(session=session, upi_intent_url=upi_intent_url)

    def confirm(self, request: ConfirmRequest) -> ConfirmResponse:
        session = self.repository.get_session(request.session_id)
        if session.status not in {"INITIATED", "PAYMENT_PENDING"}:
            raise HTTPException(
                status_code=409,
                detail=f"Session {request.session_id} cannot be confirmed from state {session.status}.",
            )
        transaction = self.repository.create_transaction(
            session_id=session.session_id,
            payment_status="SUCCESS",
            payment_method=request.payment_method,
            amount=session.amount,
            provider_reference=request.payment_reference,
        )
        provider = self.transactional_registry.find_for_charger(session.charger_id)
        provider_confirmation = provider.confirm_booking(session.session_id)
        updated_session = self.repository.update_session_status(
            session.session_id,
            "CONFIRMED",
            payload={"provider_confirmation": provider_confirmation},
        )
        self.repository.save_protocol_message(
            beckn_transaction_id=updated_session.protocol_transaction_id,
            action="confirm",
            direction="outbound",
            provider_id=updated_session.provider_id,
            payload=provider_confirmation,
            session_id=updated_session.session_id,
        )
        return ConfirmResponse(session=updated_session, transaction=transaction)

    def get_booking(self, session_id: str):
        return self.repository.get_session(session_id)

    def history(self, user_id: str) -> BookingHistoryResponse:
        return BookingHistoryResponse(items=self.repository.list_sessions_for_user(user_id))

    def beckn_search(self, request: BecknSearchRequest) -> dict:
        gps = request.message.intent.location["gps"].split(",")
        search_response = self.search(
            SearchRequest(
                latitude=float(gps[0]),
                longitude=float(gps[1]),
                sort_by="nearest",
            )
        )
        self.repository.save_protocol_message(
            beckn_transaction_id=request.context.transaction_id,
            action="search",
            direction="inbound",
            provider_id="aggregator",
            payload=request.model_dump(mode="json"),
            message_id=request.context.message_id,
        )
        return {
            "context": {**request.context.model_dump(mode="json"), "action": "on_search"},
            "message": {
                "catalog": {
                    "providers": [
                        {
                            "id": "mock-charge-net",
                            "descriptor": {"name": "Mock Charge Net"},
                            "items": [
                                {
                                    "id": charger.id,
                                    "descriptor": {"name": charger.name},
                                    "price": {
                                        "currency": charger.currency,
                                        "value": str(charger.price_per_kwh or charger.pricing_text or "N/A"),
                                    },
                                    "location": {
                                        "gps": (
                                            f"{charger.location.lat},{charger.location.lng}"
                                            if charger.location
                                            else ""
                                        )
                                    },
                                    "tags": [
                                        {"code": "power_kw", "value": str(charger.power_kw or "unknown")},
                                        {
                                            "code": "availability",
                                            "value": charger.availability_status,
                                        },
                                        {
                                            "code": "booking_mode",
                                            "value": charger.booking_mode,
                                        },
                                        {
                                            "code": "data_origin",
                                            "value": charger.data_origin,
                                        },
                                    ],
                                }
                                for charger in search_response.results
                            ],
                        }
                    ]
                }
            },
        }

    def beckn_select(self, request: BecknSelectRequest) -> dict:
        quote = self.select(
            SelectRequest(
                charger_id=request.message.order.item.id,
                estimated_units_kwh=request.message.order.units_kwh,
            )
        )
        self.repository.save_protocol_message(
            beckn_transaction_id=request.context.transaction_id,
            action="select",
            direction="inbound",
            provider_id=quote.charger.provider_id,
            payload=request.model_dump(mode="json"),
            message_id=request.context.message_id,
        )
        return {
            "context": {**request.context.model_dump(mode="json"), "action": "on_select"},
            "message": {
                "order": {
                    "provider": {"id": quote.charger.provider_id},
                    "items": [{"id": quote.charger.id}],
                    "quote": {
                        "id": quote.quote_id,
                        "price": {
                            "currency": quote.currency,
                            "value": str(quote.estimated_amount),
                        },
                    },
                }
            },
        }

    def beckn_init(self, request: BecknInitRequest) -> dict:
        init_response = self.init(
            InitRequest(
                user_id=request.message.customer.get("id", "user-demo"),
                charger_id=request.message.order.item.id,
                estimated_units_kwh=request.message.order.units_kwh,
            )
        )
        self.repository.save_protocol_message(
            beckn_transaction_id=request.context.transaction_id,
            action="init",
            direction="inbound",
            provider_id=init_response.session.provider_id,
            payload=request.model_dump(mode="json"),
            message_id=request.context.message_id,
            session_id=init_response.session.session_id,
        )
        return {
            "context": {**request.context.model_dump(mode="json"), "action": "on_init"},
            "message": {
                "order": {
                    "id": init_response.session.session_id,
                    "state": init_response.session.status,
                    "quote": {
                        "id": init_response.session.quote_id,
                        "price": {
                            "currency": "INR",
                            "value": str(init_response.session.amount),
                        },
                    },
                    "payment": {"uri": init_response.upi_intent_url},
                }
            },
        }

    def beckn_confirm(self, request: BecknConfirmRequest) -> dict:
        confirm_response = self.confirm(
            ConfirmRequest(
                session_id=request.message.order.id,
                payment_reference=request.message.order.payment.reference,
                payment_method=request.message.order.payment.method,
            )
        )
        self.repository.save_protocol_message(
            beckn_transaction_id=request.context.transaction_id,
            action="confirm",
            direction="inbound",
            provider_id=confirm_response.session.provider_id,
            payload=request.model_dump(mode="json"),
            message_id=request.context.message_id,
            session_id=confirm_response.session.session_id,
        )
        return {
            "context": {**request.context.model_dump(mode="json"), "action": "on_confirm"},
            "message": {
                "order": {
                    "id": confirm_response.session.session_id,
                    "state": confirm_response.session.status,
                    "payment": {
                        "status": confirm_response.transaction.payment_status,
                        "reference": confirm_response.transaction.provider_reference,
                    },
                }
            },
        }


orchestrator = BookingOrchestrator()
