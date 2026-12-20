# S12 Integrated verification and operating documentation

## Goal

Verify all seven workflows through the browser and leave reproducible setup and troubleshooting instructions. [Use cases](../../product/use-cases.md) · [Overall completion criteria](../plan.md#completion-criteria)

## Context at the start of this step

This step consolidates the evidence recorded during feature implementation. Run the single FastAPI service with the compatibility combination established by S01 and a disposable qBittorrent data set. [Project README](../../../README.md), [configuration example](../../../config.yaml.example), [tracker](../tracker.json)

## Implementation tasks

- [x] Recreate a clean environment from the documented dependencies and configuration. Run the same documented validation command used by contributors.
- [x] Walk through UC-01 through UC-07 in the browser and map the observed results to their acceptance criteria.
- [x] Exercise disconnected client, authentication failure, missing torrent, stale refresh, repeated clicks, and uncertain asynchronous outcomes across the combined workflows.
- [x] Recheck complete torrent data after file and folder renaming and location reuse. Record that qBittorrent can still locate it for seeding.
- [x] Confirm media task persistence across service restarts and availability during a torrent connection outage. Verify initialization against an existing populated database.
- [x] Add a small automated workflow for the established offline checks so future changes can repeat them. Keep live-client procedures reproducible and document their environment requirements.
- [x] Update setup and troubleshooting documentation with supported versions, configuration selection, runtime database location and backup or restore procedure, operation feedback, and recoverable failures.
- [x] Reconcile wiki behavior, technical decisions, step evidence, and tracker statuses. Resolve defects in their owning steps and rerun the affected checks.

## Validation

Record the supported version combination, test command results, browser procedure outcomes, and relevant evidence. Review a small-screen layout and keyboard interaction for dashboard, addition, rename preview, reseeding, recheck, and media tasks.

## Completion criteria

- Every use case has passing evidence through its normal browser entry point.
- Clean installation and restart are reproducible from the documentation, and offline automated checks pass.
- Any remaining product limitations are reflected in the wiki and technical decisions with their practical effect.
- All required steps have complete work records and tracker states consistent with their evidence.

## Implementation record

- **Changed files** — `README.md`, `.github/workflows/checks.yml`, `tests/test_workflows.py`, `tests/browser_workflows.py`, `tests/browser_recovery.py` and the development records cover operation and verification.
- **Validation** — The standalone browser walkthrough exercised UC-01 through UC-07 in Chrome with a local FastAPI process and private qBittorrent profile. `python -m unittest discover -s tests -v` passed 13 tests. `python tests/browser_workflows.py "C:\Program Files\qBittorrent\qbittorrent.exe"` passed the live scenarios and controlled browser recovery checks, including a lost create response followed by an idempotent retry. The clean Python 3.14.2 environment passed `pip check`. JavaScript syntax checks passed for all six browser scripts.
- **Decisions and deviations** — The CI job runs offline Python checks and JavaScript syntax checks. The optional Windows walkthrough also exercises actual file movement, seeded data, restart and failure recovery.
- **Follow-up** — Run the offline checks on each change and the live walkthrough before changing client compatibility.
- **Next action at completion** — Use the documented commands for release verification.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
