# Changelog

All notable changes to `reason` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Calendar Versioning](https://calver.org/).

## [Unreleased]

### Fixed

- Quote lookup preserves source lines and pages when Unicode lowercasing expands a character. Empty normalized queries now count as missing.
- Zenodo refreshes validate every requested page before replacing the publication history.
- The raw quotation check reports incomplete entries, including malformed
  items beside valid passages, and fails when any input yields no fragments.

## [2026.12.29] (planned)

### Changed

- Adopt calendar versions for development. Keep existing release identifiers.

## [0.1.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `docs/`, `docs/manuscript/`,
  `docs/api/`, `docs/guides/`, verification notes, citation metadata, tests/CI
  baseline, and version alignment.
