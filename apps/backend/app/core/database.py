from __future__ import annotations

import sqlite3
from pathlib import Path

from app.core.config import settings


def get_connection() -> sqlite3.Connection:
    database_path = Path(settings.database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS booking_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                charger_id TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                status TEXT NOT NULL,
                amount REAL NOT NULL,
                hold_expires_at TEXT,
                protocol_transaction_id TEXT NOT NULL,
                quote_id TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                payment_status TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                amount REAL NOT NULL,
                provider_reference TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS protocol_messages (
                message_id TEXT PRIMARY KEY,
                session_id TEXT,
                beckn_transaction_id TEXT NOT NULL,
                action TEXT NOT NULL,
                direction TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS search_snapshots (
                snapshot_id TEXT PRIMARY KEY,
                cache_key TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );
            """
        )

