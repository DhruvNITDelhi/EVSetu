# ADR 0001: Bootstrap Stack Choice

## Status

Accepted

## Context

The project needs to move from zero to a testable booking flow quickly while keeping the code easy to understand for new contributors.

## Decision

Use:

- `FastAPI` for backend APIs
- `SQLite` for local persistence
- `React + Vite` for the web app
- a mock provider adapter during bootstrap

## Consequences

### Positive

- fast local development
- low operational complexity for the first milestone
- clear path to production upgrades

### Negative

- some production concerns remain stubbed during bootstrap
- frontend dependency installation is still required before browser verification
- SQLite will need to be swapped for Postgres in hosted environments

