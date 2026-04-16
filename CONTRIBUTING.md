# Contributing

## Working Agreement

This repository is being built as a professional, easy-to-onboard product. Every meaningful change should leave the project easier to understand than before.

## Branching

- `main` stays deployable
- use short feature branches such as `feature/backend-search-flow`
- keep pull requests focused and reviewable

## Commit Style

Use clear, conventional commit messages when possible:

- `feat: add booking initialization flow`
- `fix: persist transaction status on confirm`
- `docs: update backend setup guide`

## Pull Request Checklist

- code builds or the gap is explicitly documented
- documentation is updated when behavior changes
- new environment variables are added to example files
- test coverage is added or a testing gap is stated
- screenshots or API examples are included for visible changes

## Documentation Process

For every significant milestone:

1. Update the relevant technical document in `docs/`
2. Add or update a dated note in `docs/status/`
3. Update `CHANGELOG.md` with a concise summary
4. Include setup or migration notes in the PR description if needed

## Definition of Done

A change is ready when:

- the implementation is understandable from scratch
- the local setup path is documented
- the operational impact is clear
- the next teammate can continue without reverse engineering intent

