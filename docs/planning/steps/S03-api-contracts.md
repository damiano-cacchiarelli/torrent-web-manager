# S03 API and client contracts

## Goal

Provide consistent contracts for existing torrent routes and the remaining feature endpoints. [Features](../../product/features.md) · [Use cases](../../product/use-cases.md) · [Contract decision](../../development/decisions/D-05.md)

## Context at the start of this step

Torrent models are plain classes. A missing torrent can return `null`, and upstream exceptions have no consistent translation. The add route currently reports success without inspecting the client result. [Models and interface](../../../src/clients/base_client.py), [adapter](../../../src/clients/qbittorrent/qbitttorrent_client.py), [torrent routes](../../../src/api/torrents.py), [router](../../../src/api/router.py)

## Implementation tasks

- [x] Record the existing methods, routes, query parameters, and response fields used by the browser. Preserve these callers when strengthening behavior.
- [x] Define validated request and response models where they add boundary checks. Keep raw torrent state and existing fields available, and avoid shared mutable file-list defaults.
- [x] Define error outcomes for invalid input, missing instance or torrent, rejected operation, upstream authentication failure, timeout, and unavailable client. Keep secrets and internal traces out of browser messages.
- [x] Translate adapter errors at a consistent API boundary. Use 404 for missing resources and documented HTTP outcomes for validation and upstream failures.
- [x] Define normalized state groups for dashboard filters while retaining the raw state. Cover unknown states and the supported version's paused or stopped variants.
- [x] Specify add, rename, location, and recheck request outcomes. Record how accepted, pending, complete, rejected, and uncertain outcomes are represented.
- [x] Record the selected endpoint shapes and examples in this step's implementation record for S04 and later feature steps.

## Validation

Run focused boundary checks with a fake client for a successful list and detail, empty list, missing hash, unknown instance, invalid request, client rejection, authentication failure, and timeout. Verify that existing browser calls still work with the strengthened routes and fields.

## Completion criteria

- Every currently exposed torrent route has documented success and failure behavior with boundary evidence.
- Unknown client state values remain visible and can be filtered consistently.
- D-05 specifies how uncertain operation outcomes are reconciled before a retry.

## Implementation record

- **Changed files** — `src/api/torrents.py`, `src/main.py`, `src/clients/base_client.py` and the qBittorrent adapter implement validation, state groups and error translation.
- **Validation** — FastAPI boundary tests exercise successful and empty lists, missing resources, malformed hashes, rejected additions, authentication failures and timeouts. The browser uses the same list, detail and recheck routes against a live instance.
- **Decisions and deviations** — D-05 preserves GET list/detail, POST add/recheck and `client_name`. Add also accepts a JSON body. Rename accepts `kind`, `old_path`, `new_name` and `file_index` for files. Location accepts `current_path` and `location`. Validation returns 422, missing resources 404, conflicts 409, access failures 502, connection failures 503 and timeouts 504. See the [API reference](../../development/api.md) for response fields and errors omitted from OpenAPI.
- **Follow-up** — Use `/docs` to inspect the FastAPI contract when updating a caller.
- **Next action at completion** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
