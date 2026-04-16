# Integrations

## Overview

The product now separates discovery from transactional booking.

### Discovery adapters

- `Open Charge Map`
- `Google Places`
- `Mappls`

These adapters answer:

- what chargers are nearby
- what connectors and power levels are reported
- what address and distance information is available

These sources are treated as `DISCOVERY_ONLY` unless a transactional provider can actually book them.

### Transactional adapters

- `UEI / Beckn BPPs` for future production booking flows
- `Direct charging-network APIs` for future production booking flows
- optional `Demo Transactional Provider` for local demo booking and automated tests

These adapters answer:

- whether a charger is actually bookable
- live or provider-backed pricing
- booking initialization and confirmation

## Environment Variables

### Discovery

- `EV_BAP_OPEN_CHARGE_MAP_API_KEY`
- `EV_BAP_GOOGLE_PLACES_API_KEY`
- `EV_BAP_MAPPLS_ACCESS_TOKEN`

### Transactional

- `EV_BAP_ENABLE_DEMO_TRANSACTIONAL_PROVIDER`

Set the demo provider to `true` only when you intentionally want bookable demo stations in local development or tests.

## Result Labels

Each charger result now carries two trust labels:

- `data_origin`: `live` or `demo`
- `booking_mode`: `BOOKABLE` or `DISCOVERY_ONLY`

This lets the UI clearly distinguish:

- real nearby charger discovery from external APIs
- demo-only bookable stations
- future live transactional providers

## Current Operational Reality

- real discovery works only when the corresponding API credentials are configured
- browser geolocation is used for live user coordinates in the web app
- booking remains limited to explicitly enabled transactional adapters
- if no transactional provider is enabled, all live results are shown as `DISCOVERY_ONLY`

