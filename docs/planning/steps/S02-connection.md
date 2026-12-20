# S02 Configuration and qBittorrent connection

## Goal

Make the configured instance available to the browser and expose configuration, authentication, and connection failures. [F-01](../../product/features.md#f-01-qbittorrent-connection) · [UC-01](../../product/use-cases.md#uc-01-connect-to-qbittorrent) · [Selection decision](../../development/decisions/D-01.md)

## Context at the start of this step

The configuration loader falls back to empty settings after an exception. The browser hardcodes `QBIT_HOME`, and client construction authenticates on each request. The configured timeout is unused. [Configuration](../../../src/config.py), [client manager](../../../src/services/client_manager.py), [public API](../../../src/api/public.py), [browser API](../../../src/web-ui/app/api.js), [example](../../../config.yaml.example)

## Implementation tasks

- [x] Validate configured names, addresses, credentials, and timeouts. Report missing secret references and malformed configuration with actionable errors.
- [x] Replace silent fallback with an explicit configuration status that the API can expose. Keep media task availability independent of torrent connection failures.
- [x] Define a deterministic active-instance rule for the existing configuration list. Expose the selected name and connection status through an API response that excludes credentials.
- [x] Pass the configured timeout into the client wrapper and handle connection and authentication failures using the contract completed in S03.
- [x] Define client session ownership and expiry handling. Preserve correct behavior across concurrent requests without relying on a mutable global selection.
- [x] Record the active-instance rule and setup procedure in D-01 and the configuration documentation.

## Validation

Check valid configuration with an instance name other than `QBIT_HOME`, zero torrents, missing configuration, invalid YAML, a missing environment secret, duplicate names, wrong credentials, unreachable host, and timeout. Confirm the public configuration response excludes secrets.

## Completion criteria

- A configured name can be used by the frontend without changing JavaScript.
- Connection failures and an empty torrent list produce distinguishable API outcomes.
- Torrent connection failures allow the service to support media task routes when implemented.

## Implementation record

- **Changed files** — `src/config.py`, `src/services/client_manager.py`, `src/api/public.py` and the README validate YAML, select the first named instance and configure per-thread sessions.
- **Validation** — The browser connected to `Test studio`, loaded an empty list, and displayed an error with an unreachable instance. Config tests cover missing files or secrets, invalid YAML, duplicate names, addresses and timeouts. API tests cover authentication failures, timeouts and sanitized public fields.
- **Decisions and deviations** — D-01 retains explicit named API calls and chooses the first YAML entry for new dashboard sessions.
- **Follow-up** — Restart after a configuration change and verify the dashboard connection status.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
