from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    BecknConfirmRequest,
    BecknInitRequest,
    BecknSearchRequest,
    BecknSelectRequest,
    ConfirmRequest,
    InitRequest,
    SearchRequest,
    SelectRequest,
)
from app.services.orchestrator import orchestrator

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ev-charging-aggregator-bap"}


@router.get("/")
def root() -> dict[str, str]:
    return {
        "name": "ev-charging-aggregator-bap",
        "message": "Use /api/v1/* for app APIs or /search,/select,/init,/confirm for Beckn-style flows.",
    }


@router.post("/api/v1/chargers/search")
def search_chargers(request: SearchRequest):
    return orchestrator.search(request)


@router.post("/api/v1/bookings/select")
def select_charger(request: SelectRequest):
    return orchestrator.select(request)


@router.post("/api/v1/bookings/init")
def init_booking(request: InitRequest):
    return orchestrator.init(request)


@router.post("/api/v1/bookings/confirm")
def confirm_booking(request: ConfirmRequest):
    return orchestrator.confirm(request)


@router.get("/api/v1/bookings/{session_id}")
def get_booking(session_id: str):
    try:
        return orchestrator.get_booking(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/v1/users/{user_id}/history")
def get_history(user_id: str):
    return orchestrator.history(user_id)


@router.post("/search")
def beckn_search(request: BecknSearchRequest):
    return orchestrator.beckn_search(request)


@router.post("/select")
def beckn_select(request: BecknSelectRequest):
    return orchestrator.beckn_select(request)


@router.post("/init")
def beckn_init(request: BecknInitRequest):
    return orchestrator.beckn_init(request)


@router.post("/confirm")
def beckn_confirm(request: BecknConfirmRequest):
    return orchestrator.beckn_confirm(request)

