from __future__ import annotations

import json
from uuid import uuid4

from app.core.database import get_connection
from app.core.time import utc_now_iso
from app.models.schemas import BookingSession, TransactionRecord


class SessionRepository:
    def ensure_user(self, user_id: str) -> None:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO users (id, name, phone, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, "Demo User", "+91-9999999999", utc_now_iso()),
            )

    def create_session(
        self,
        user_id: str,
        charger_id: str,
        provider_id: str,
        status: str,
        amount: float,
        hold_expires_at: str | None,
        protocol_transaction_id: str,
        quote_id: str,
        payload: dict,
    ) -> BookingSession:
        timestamp = utc_now_iso()
        session_id = f"ses-{uuid4().hex[:12]}"
        serialized_payload = json.dumps(payload)
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO booking_sessions (
                    session_id, user_id, charger_id, provider_id, status, amount,
                    hold_expires_at, protocol_transaction_id, quote_id, payload_json,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    user_id,
                    charger_id,
                    provider_id,
                    status,
                    amount,
                    hold_expires_at,
                    protocol_transaction_id,
                    quote_id,
                    serialized_payload,
                    timestamp,
                    timestamp,
                ),
            )

        return self.get_session(session_id)

    def update_session_status(
        self,
        session_id: str,
        status: str,
        payload: dict | None = None,
    ) -> BookingSession:
        existing = self.get_session(session_id)
        merged_payload = dict(existing.payload)
        if payload:
            merged_payload.update(payload)
        with get_connection() as connection:
            connection.execute(
                """
                UPDATE booking_sessions
                SET status = ?, payload_json = ?, updated_at = ?
                WHERE session_id = ?
                """,
                (
                    status,
                    json.dumps(merged_payload),
                    utc_now_iso(),
                    session_id,
                ),
            )
        return self.get_session(session_id)

    def get_session(self, session_id: str) -> BookingSession:
        with get_connection() as connection:
            row = connection.execute(
                "SELECT * FROM booking_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        if row is None:
            raise ValueError(f"Booking session {session_id} was not found.")
        return BookingSession(
            session_id=row["session_id"],
            user_id=row["user_id"],
            charger_id=row["charger_id"],
            provider_id=row["provider_id"],
            status=row["status"],
            amount=row["amount"],
            hold_expires_at=row["hold_expires_at"],
            protocol_transaction_id=row["protocol_transaction_id"],
            quote_id=row["quote_id"],
            payload=json.loads(row["payload_json"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_sessions_for_user(self, user_id: str) -> list[BookingSession]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT * FROM booking_sessions
                WHERE user_id = ?
                ORDER BY created_at DESC
                """,
                (user_id,),
            ).fetchall()
        return [
            BookingSession(
                session_id=row["session_id"],
                user_id=row["user_id"],
                charger_id=row["charger_id"],
                provider_id=row["provider_id"],
                status=row["status"],
                amount=row["amount"],
                hold_expires_at=row["hold_expires_at"],
                protocol_transaction_id=row["protocol_transaction_id"],
                quote_id=row["quote_id"],
                payload=json.loads(row["payload_json"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def create_transaction(
        self,
        session_id: str,
        payment_status: str,
        payment_method: str,
        amount: float,
        provider_reference: str | None,
    ) -> TransactionRecord:
        transaction_id = f"txn-{uuid4().hex[:12]}"
        timestamp = utc_now_iso()
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO transactions (
                    transaction_id, session_id, payment_status, payment_method,
                    amount, provider_reference, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    transaction_id,
                    session_id,
                    payment_status,
                    payment_method,
                    amount,
                    provider_reference,
                    timestamp,
                ),
            )
        return TransactionRecord(
            transaction_id=transaction_id,
            session_id=session_id,
            payment_status=payment_status,
            payment_method=payment_method,
            amount=amount,
            provider_reference=provider_reference,
            created_at=timestamp,
        )

    def save_protocol_message(
        self,
        beckn_transaction_id: str,
        action: str,
        direction: str,
        provider_id: str,
        payload: dict,
        session_id: str | None = None,
        message_id: str | None = None,
    ) -> str:
        generated_message_id = message_id or f"msg-{uuid4().hex[:12]}"
        with get_connection() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO protocol_messages (
                    message_id, session_id, beckn_transaction_id, action, direction,
                    provider_id, payload_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    generated_message_id,
                    session_id,
                    beckn_transaction_id,
                    action,
                    direction,
                    provider_id,
                    json.dumps(payload),
                    utc_now_iso(),
                ),
            )
        return generated_message_id

    def save_search_snapshot(self, cache_key: str, payload: dict, expires_at: str) -> None:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO search_snapshots (snapshot_id, cache_key, payload_json, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    f"snap-{uuid4().hex[:12]}",
                    cache_key,
                    json.dumps(payload),
                    utc_now_iso(),
                    expires_at,
                ),
            )
