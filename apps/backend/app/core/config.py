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

