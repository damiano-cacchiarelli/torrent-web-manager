# S15 Container diagnostic logging

## Goal

Make service startup, configuration failures, qBittorrent failures, and task storage errors visible in the `manager` console. [Issue #7](https://github.com/damiano-cacchiarelli/torrent-web-manager/issues/7) · [S02](S02-connection.md) · [S10](S10-task-storage.md) · [S13](S13-container-releases.md)

## Implementation tasks

- [x] Write timestamped application logs to the console with severity, component, and outcome.
- [x] Report startup and configuration, qBittorrent, and storage failures with operational context.
- [x] Expose and document the application log level through `TWM_LOG_LEVEL`.
- [x] Keep credentials, authentication headers, and full magnet URLs out of diagnostic and HTTP access logs.

## Validation

Inspect console logs with valid and invalid configuration, an unreachable qBittorrent instance, and an unusable SQLite path. Exercise an add request submitted through the legacy query string, and verify that debug logging adds operational details while excluding secrets and magnet links.

## Completion criteria

- Operators can see each outcome and identify the failing operation and configured instance where applicable.
- The documented environment variable controls application verbosity.
- The console checks confirm that credentials, authentication headers, and full magnet URLs remain private.

## Implementation record

- **Changed files** — `src/console_logging.py` configures UTC stderr logging and omits query strings from access entries. `src/main.py`, `src/services/client_manager.py`, and `src/api/torrents.py` report startup, configuration errors, qBittorrent failures, and SQLite errors. `src/config.py`, `config.yaml.example`, `.env.example`, and `README.md` document and use the environment setting in place of the unused YAML setting. `tests/test_console_logging.py` checks Uvicorn access formatting and `tests/test_workflows.py` checks logging for a failed SQLite insert that carries a magnet link.
- **Validation** — `python -m unittest discover -s tests -v` passed all 22 tests on Windows outside the sandbox, where asyncio could open loopback sockets. Built the image and inspected `docker compose logs --no-color manager` on a disposable stack. Verified startup at INFO, healthy task storage, qBittorrent unavailable on list and legacy add requests, SQLite failure with `SQLITE_CANTOPEN`, additional context at DEBUG, and a sanitized configuration error with an invalid level fallback. Synthetic credentials, authentication headers, and magnet links were absent from the captured output. The stack and its volume were removed.
- **Decisions** — Default application logging to INFO and keep Uvicorn's level independent. Use fixed outcomes and exception types for qBittorrent failures and the SQLite error name for database failures. Resolve logged instance names against configuration. Keep qBittorrent connections and SQLite initialization lazy.
- **Follow-up** — Repeat the console checks after changes to Uvicorn access logging or error handling.
- **Next action at completion** — Merge the verified pull request into `develop` and tag the merge commit for the next beta.

### Work history

- 2026-11-29 — Implemented and verified console diagnostics for issue #7.
- 2026-11-29 — Committed the implementation as `d3d63df` and opened [PR #9](https://github.com/damiano-cacchiarelli/torrent-web-manager/pull/9) for `v0.1.0-beta.3`.
- 2026-12-19 — Confirmed PR #9 was integrated in `4bf2f72`. See the [release history](../../../CHANGELOG.md).
