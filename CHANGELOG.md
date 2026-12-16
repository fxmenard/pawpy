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
