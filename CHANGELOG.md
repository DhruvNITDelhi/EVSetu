# Changelog

All notable changes to this project will be documented in this file.

The format loosely follows Keep a Changelog and the project uses calendar-date milestone notes during the bootstrap phase.

## [2026-04-16] Bootstrap

### Added

- Initial monorepo structure for backend, web, and documentation
- FastAPI backend scaffold with Beckn-style booking flow
- mock EV charging provider adapter
- SQLite persistence for sessions, transactions, and protocol messages
- React web scaffold for charger discovery and booking
- GitHub workflow and collaboration templates

### Changed

- Web app now requests browser geolocation and uses it for charger searches when permission is granted
- Web UI now explicitly discloses that charger inventory is still sourced from the local mock provider
