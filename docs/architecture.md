# Architecture

## System Context

The product is a Beckn-compatible EV charging aggregator BAP with a lightweight customer-facing web application.

```text
Web Client
  -> App-facing Backend APIs
  -> Booking Orchestrator
  -> Provider Adapter Layer
  -> Beckn Gateway / Direct BPPs
```

For the bootstrap milestone, discovery is wired for real external data sources when credentials are configured, while transactional booking remains intentionally separate.

## Core Decisions

### 1. Backend-first delivery

The backend is the product. It owns:

- protocol translation
- booking state
- payment state
- response normalization
- persistence and supportability

### 2. Clean separation between app APIs and protocol APIs

The repository exposes two layers:

- app-facing endpoints under `/api/v1/*`
- Beckn-style endpoints at `/search`, `/select`, `/init`, `/confirm`

This keeps the frontend free from protocol-specific payload complexity while still allowing protocol-aligned development and testing.

### 3. Discovery and booking are separate adapter families

Each adapter family is responsible for a different job:

#### Discovery adapters

- nearby charger discovery
- connector and power normalization
- source labeling as live discovery data

#### Transactional adapters

- quote generation
- booking initialization
- booking confirmation

The rest of the system works with a normalized charger and session model and does not assume discovery implies bookability.

## Backend Modules

```text
apps/backend/app
├── api/              # FastAPI route handlers
├── core/             # config and database bootstrap
├── models/           # request/response schemas
├── repositories/     # SQLite persistence
└── services/         # cache, providers, orchestration
```

## Data Model

### Users

- `id`
- `name`
- `phone`
- `created_at`

### Booking Sessions

- `session_id`
- `user_id`
- `charger_id`
- `provider_id`
- `status`
- `amount`
- `hold_expires_at`
- `protocol_transaction_id`
- `quote_id`
- `payload_json`

### Transactions

- `transaction_id`
- `session_id`
- `payment_status`
- `payment_method`
- `amount`
- `provider_reference`

### Protocol Messages

- `message_id`
- `session_id`
- `beckn_transaction_id`
- `action`
- `direction`
- `provider_id`
- `payload_json`

## Search and Booking Flow

### Search

1. Client sends latitude and longitude.
2. Orchestrator checks a short-lived cache.
3. Discovery adapters query configured live data sources.
4. Transactional adapters optionally contribute bookable results.
5. Results are normalized with `live/demo` and `bookable/discovery-only` labels.
6. Results are sorted by nearest or cheapest.
7. Results are snapshotted for observability.

### Select

1. User selects a charger and desired energy estimate.
2. Provider adapter validates availability.
3. A normalized quote is returned.

### Init

1. Backend creates a booking session.
2. Provider adapter simulates a short reservation hold.
3. Session is persisted with `INITIATED` state.
4. Backend returns a UPI-style payment intent URL.

### Confirm

1. Client submits payment reference.
2. Backend records a transaction.
3. Provider adapter confirms the booking.
4. Session transitions to `CONFIRMED`.

## Production Evolution Path

The current implementation is intentionally local-first. A production version should add:

- signed Beckn outbound client
- asynchronous callback ingestion
- retry and timeout policy
- webhook authentication
- real transactional provider integrations for live booking
- real payment PSP integration
- managed Postgres instead of SQLite
- deployment environment separation
