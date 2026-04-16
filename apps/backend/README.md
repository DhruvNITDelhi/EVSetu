# Backend

FastAPI implementation of the EV charging aggregator BAP.

## Responsibilities

- charger discovery
- booking orchestration
- session persistence
- payment status tracking
- Beckn-style endpoint exposure

## Run

```bash
pip install -e .
uvicorn app.main:app --reload
```

## Key Routes

- `GET /health`
- `POST /api/v1/chargers/search`
- `POST /api/v1/bookings/select`
- `POST /api/v1/bookings/init`
- `POST /api/v1/bookings/confirm`
- `POST /search`
- `POST /select`
- `POST /init`
- `POST /confirm`

