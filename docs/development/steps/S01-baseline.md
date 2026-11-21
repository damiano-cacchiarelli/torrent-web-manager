# S01 Reproducible baseline and client compatibility

## Goal

Establish a runnable environment and verify the client behaviors needed by torrent operations. [Tracker](../tracker.json) · [Compatibility decision](../decisions.md#d-02-client-compatibility-and-operation-outcomes)

## Context and entry points

The dependency list omits direct imports used by configuration. Client versions are unpinned, and file renaming uses parameters that need compatibility verification. [Dependencies](../../../requirements.txt), [configuration](../../../src/config.py), [qBittorrent adapter](../../../src/clients/qbittorrent/qbitttorrent_client.py), [startup](../../../src/main.py)

## Implementation tasks

- [x] Choose and record a supported Python version that handles the repository's existing syntax, plus qBittorrent, Web API, and wrapper versions.
- [x] Install from a clean environment, add the directly imported `PyYAML` and `python-dotenv` dependencies, and record reproducible dependency constraints after verifying compatibility.
- [x] Establish the minimal test command and development dependencies needed for adapter and FastAPI boundary checks. Use isolated client responses and temporary databases.
- [x] Run the existing startup, list, detail, add, and recheck entry points and record failures to resolve in the owning step.
- [x] Verify file and folder rename signatures, successful and rejected add responses, queued and active check states, and evidence available after a check finishes.
- [x] Exercise location changes with pre-existing complete and partial data on a disposable instance, including stopped torrents and automatic management settings. Record the effect on data and torrent state.
- [x] Resolve D-02, D-03, and D-04 with version-specific evidence and the supported implementation sequence. Link any remaining limitation to the affected step.

## Validation

Record the installation command, selected versions, and results of starting `uvicorn src.main:app`. Check `/api/ping`, `/api/version`, `/`, the configured torrent list, and a torrent detail response. Use a harmless test torrent for live API checks and record request inputs and outcomes with secrets removed.

## Completion criteria

- Clean installation and startup are reproducible with the documented dependency set.
- The test command and configuration procedure are recorded for later steps.
- Version and compatibility evidence is available for add, rename, recheck, and reseeding work. Any unsupported behavior has a concrete affected step and resolution path.

## Implementation record

- **Changed files** — `requirements.txt`, `requirements-dev.txt`, `tests/live_profile.py`, `tests/test_workflows.py` and `tests/browser_workflows.py` establish the runtime and the disposable compatibility environment.
- **Validation** — Installed the pinned direct requirements in a new Python 3.14.2 venv. `pip check` passed. Uvicorn served ping, version, the dashboard and torrent details. The private profile reported qBittorrent 5.1.2 and Web API 2.11.4. The browser added a URL and a magnet, renamed verified data and reused a directory containing existing files.
- **Decisions and deviations** — D-02 through D-04 record the tested wrapper (2025.11.1), path signatures, asynchronous outcomes and location side effects.
- **Follow-up** — Repeat the isolated live walkthrough when changing the supported client or wrapper.
- **Next action** — Retain these checks in the integrated S12 walkthrough.

### Work history

- 2026-11-21 — Implemented and verified the scope above in the working tree.
