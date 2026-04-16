# API Contracts

## App-facing APIs

### `POST /api/v1/chargers/search`

Request:

```json
{
  "user_id": "user-demo",
  "latitude": 28.6139,
  "longitude": 77.209,
  "radius_km": 12,
  "sort_by": "cheapest"
}
```

Response:

```json
{
  "transaction_id": "txn-123",
  "cached": false,
  "sources": [
    {
      "id": "open_charge_map",
      "label": "Open Charge Map",
      "category": "discovery",
      "status": "active",
      "detail": "Open Charge Map returned 10 chargers."
    }
  ],
  "results": [
    {
      "id": "charger-delhi-001",
      "provider_id": "open-charge-map",
      "name": "Connaught Place Fast Charge Hub",
      "price_per_kwh": 22.0,
      "pricing_text": "Rs 22/kWh",
      "distance_km": 1.8,
      "data_origin": "live",
      "booking_mode": "DISCOVERY_ONLY",
      "source_label": "Open Charge Map"
    }
  ]
}
```

### `POST /api/v1/bookings/select`

Returns a normalized quote for the selected charger.

### `POST /api/v1/bookings/init`

Creates a booking session and returns:

- `session_id`
- `status`
- `hold_expires_at`
- `upi_intent_url`

### `POST /api/v1/bookings/confirm`

Confirms payment and transitions the booking to `CONFIRMED`.

### `GET /api/v1/bookings/{session_id}`

Fetches a single booking session snapshot.

### `GET /api/v1/users/{user_id}/history`

Returns booking history for a given user.

## Beckn-style APIs

The backend also exposes simplified Beckn-style routes for local protocol-aligned development:

- `POST /search`
- `POST /select`
- `POST /init`
- `POST /confirm`

These accept Beckn-shaped requests and return synchronous local responses that mirror the intended `on_*` payload shape. In a production Beckn deployment, these actions would be sent outbound to a gateway or BPP and reconciled through async callbacks.

## Error Handling

Errors return standard HTTP status codes with a JSON body:

```json
{
  "detail": "Charger charger-delhi-999 was not found."
}
```

## Health Check

### `GET /health`

Response:

```json
{
  "status": "ok",
  "service": "ev-charging-aggregator-bap"
}
```
