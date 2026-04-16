from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field


class Settings(BaseModel):
    app_name: str = "ev-charging-aggregator-bap"
    default_country: str = Field(default_factory=lambda: os.getenv("EV_BAP_DEFAULT_COUNTRY", "IND"))
    default_city: str = Field(default_factory=lambda: os.getenv("EV_BAP_DEFAULT_CITY", "std:011"))
    cache_ttl_seconds: int = Field(
        default_factory=lambda: int(os.getenv("EV_BAP_CACHE_TTL_SECONDS", "300"))
    )
    request_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("EV_BAP_REQUEST_TIMEOUT_SECONDS", "10"))
    )
    open_charge_map_api_key: str | None = Field(
        default_factory=lambda: os.getenv("EV_BAP_OPEN_CHARGE_MAP_API_KEY")
    )
    google_places_api_key: str | None = Field(
        default_factory=lambda: os.getenv("EV_BAP_GOOGLE_PLACES_API_KEY")
    )
    mappls_access_token: str | None = Field(
        default_factory=lambda: os.getenv("EV_BAP_MAPPLS_ACCESS_TOKEN")
    )
    enable_demo_transactional_provider: bool = Field(
        default_factory=lambda: os.getenv("EV_BAP_ENABLE_DEMO_TRANSACTIONAL_PROVIDER", "false")
        .strip()
        .lower()
        in {"1", "true", "yes", "on"}
    )
    bap_id: str = Field(default_factory=lambda: os.getenv("EV_BAP_BAP_ID", "ev-bap.local"))
    bap_uri: str = Field(
        default_factory=lambda: os.getenv("EV_BAP_BAP_URI", "http://127.0.0.1:8000")
    )
    database_path: Path = Field(
        default_factory=lambda: Path(
            os.getenv(
                "EV_BAP_DATABASE_PATH",
                str(Path(__file__).resolve().parents[2] / "data" / "ev_aggregator.db"),
            )
        )
    )


settings = Settings()
