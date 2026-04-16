from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ["EV_BAP_DATABASE_PATH"] = str(Path(tempfile.gettempdir()) / "ev_aggregator_test.db")
os.environ["EV_BAP_ENABLE_DEMO_TRANSACTIONAL_PROVIDER"] = "true"

from fastapi.testclient import TestClient

from app.core.database import initialize_database
from app.main import app


class AggregatorFlowTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        initialize_database()
        cls.client = TestClient(app)

    def test_search_init_confirm_flow(self) -> None:
        search_response = self.client.post(
            "/api/v1/chargers/search",
            json={
                "user_id": "user-demo",
                "latitude": 28.6139,
                "longitude": 77.2090,
                "radius_km": 20,
                "sort_by": "cheapest",
            },
        )
        self.assertEqual(search_response.status_code, 200)
        payload = search_response.json()
        self.assertGreaterEqual(len(payload["results"]), 1)
        self.assertGreaterEqual(len(payload["sources"]), 1)
        self.assertEqual(payload["results"][0]["booking_mode"], "BOOKABLE")

        charger_id = payload["results"][0]["id"]

        init_response = self.client.post(
            "/api/v1/bookings/init",
            json={
                "user_id": "user-demo",
                "charger_id": charger_id,
                "estimated_units_kwh": 15,
            },
        )
        self.assertEqual(init_response.status_code, 200)
        init_payload = init_response.json()
        self.assertEqual(init_payload["session"]["status"], "INITIATED")

        session_id = init_payload["session"]["session_id"]

        confirm_response = self.client.post(
            "/api/v1/bookings/confirm",
            json={
                "session_id": session_id,
                "payment_reference": "upi-ref-123",
                "payment_method": "upi_intent",
            },
        )
        self.assertEqual(confirm_response.status_code, 200)
        confirm_payload = confirm_response.json()
        self.assertEqual(confirm_payload["session"]["status"], "CONFIRMED")
        self.assertEqual(confirm_payload["transaction"]["payment_status"], "SUCCESS")

    def test_beckn_search_route(self) -> None:
        response = self.client.post(
            "/search",
            json={
                "context": {
                    "domain": "energy",
                    "action": "search",
                    "country": "IND",
                    "city": "std:011",
                    "core_version": "1.1.0",
                    "bap_id": "ev-bap.local",
                    "bap_uri": "http://127.0.0.1:8000",
                    "transaction_id": "beckn-txn-001",
                    "message_id": "beckn-msg-001",
                    "timestamp": "2026-04-16T12:00:00Z",
                },
                "message": {"intent": {"location": {"gps": "28.6139,77.2090"}}},
            },
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["context"]["action"], "on_search")
        self.assertIn("catalog", payload["message"])


if __name__ == "__main__":
    unittest.main()
