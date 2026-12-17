# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `PAWService` entry point with `content`, `databases`, `users` and `groups` services.
- OAuth 2.0 authorization-code flow (PKCE, loopback redirect, refresh, token cache),
  bearer-token and Planning Analytics as a Service API-key authentication.
- `PAWService.tm1(database)`: a TM1py `TM1Service` that goes through PAW.
- Experimental `SessionLogin` (`user=`/`password=`): web-UI style `POST /login` for PAW without OAuth.
- `examples/smoke_test.py`: step-by-step first test against a live PAW.
- Offline test suite (`responses`).
- `examples/list_assets.py` (every asset under a folder, with its type) and
  `examples/probe_path.py` (which URL form a PAW accepts for asset paths).
- `examples/inspect_asset.py` also reports keys that look like a server reference.

### Fixed
- Asset paths keep plain `/` in URLs (web servers in front of PAW reject `%2F`).
- Content path lookups below the top level fall back to `/pacontent/v1` with
  double-encoded slashes when `/api/v1/content` answers 404 (seen on PAW 2.1.25).
