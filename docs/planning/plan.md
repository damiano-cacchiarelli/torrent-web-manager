# Development plan

Implement the seven features and use cases in the product specification for one configured qBittorrent instance. Preserve the shared torrent client interface, API-mediated file operations, SQLite persistence, and the single FastAPI service. [Product requirements](../product/features.md)

## Historical code baseline

The baseline is commit `91d3abe619d840b2664af1f2ba2e7667cbb9db80`. These observations come from reading the repository. The table describes the project before S01. For current behavior see the [architecture](../development/architecture.md).

| Area | Existing implementation | Work to complete |
| --- | --- | --- |
| Startup | FastAPI mounts `/api` and serves `src/web-ui`. | Verify clean installation. `src/config.py` imports `yaml` and `dotenv`, which are absent from the direct dependency list. |
| Configuration | YAML supports a list of named instances and environment variable secrets. | Surface configuration and connection failures, apply the configured timeout, and replace the frontend's hardcoded `QBIT_HOME` selection. |
| Client abstraction | The adapter lists torrents and files, adds torrents, and requests rechecks. | Define reliable errors and outcomes. Verify rename signatures and add folder and reseeding operations. |
| API | List, detail, add, and recheck routes exist. | Handle missing torrents, rejected operations, and upstream errors consistently. Add the missing feature endpoints. |
| Dashboard | The table displays name, progress, raw state, and category. | Add search, combined filters, refresh controls, empty and error states, and freshness information. |
| Torrent details | File list, save path, refresh, and recheck controls exist. | Track operation outcomes and implement rename previews and reseeding. File names are currently inserted as HTML strings. |
| Addition | The API passes `magnet` to the adapter and returns `status: ok`. | Interpret the client result and provide the input form and actionable feedback. |
| Media tasks | SQLite dependencies and a zero-byte tracked `database.db` exist. | Implement schema initialization, transactions, API, and UI. |
| Verification | The repository has no test directory or automated workflow. | Establish focused checks for integration boundaries and the seven user workflows. |

Source entry points are identified in each step. Preserve existing routes and configured instance names as their behavior is strengthened.

## Development sequence

The tracker stores the dependency graph and live statuses. The sequence below supplies the implementation rationale. [Tracker](tracker.json)

| Step | Deliverable | Purpose |
| --- | --- | --- |
| [S01](steps/S01-baseline.md) | Reproducible environment and compatibility evidence | Verify startup and settle API behavior that affects later operations. |
| [S02](steps/S02-connection.md) | Reliable configuration and connection handling | Make the configured instance available to the UI and expose failures. |
| [S03](steps/S03-api-contracts.md) | Stable API and adapter contracts | Establish consistent validation, errors, and torrent state handling. |
| [S04](steps/S04-ui-foundation.md) | Shared UI request and feedback handling | Give all workflows consistent loading, error, and rendering behavior. |
| [S05](steps/S05-dashboard.md) | Searchable, filterable dashboard | Complete the torrent consultation workflow. |
| [S06](steps/S06-add-torrent.md) | Torrent addition from the browser | Complete magnet and URL submission with truthful feedback. |
| [S07](steps/S07-recheck.md) | Observable recheck workflow | Establish progress and outcome handling reused by reseeding. |
| [S08](steps/S08-renaming.md) | File and folder rename preview | Complete client-mediated renaming with confirmation. |
| [S09](steps/S09-reseeding.md) | Assisted reuse of existing data | Implement the verified client-side location and recheck sequence. |
| [S10](steps/S10-task-storage.md) | Persistent media task API | Add the task schema, transactional storage, and validation. |
| [S11](steps/S11-task-ui.md) | Media task interface | Complete creation, listing, and completion in the browser. |
| [S12](steps/S12-integration.md) | Integrated validation and operational documentation | Verify the complete workflows and a reproducible setup. |
| [S13](steps/S13-container-releases.md) | Docker images and GHCR release channels | Build and test the container, validate release ancestry, and publish versioned multi-platform images. |
| [S14](steps/S14-task-management.md) | Media task editing, deletion, and magnet links | Extend task storage and browser management and verify the upgrade from beta.1. |
| [S15](steps/S15-diagnostic-logging.md) | Container diagnostics | Help operators diagnose startup, upstream operations, and task storage from the service console. |
| [S16](steps/S16-vue-frontend.md) | Vue frontend and Vite build | Migrate the browser workflows and verify the built frontend. |
| [S17](steps/S17-header-version.md) | Running version in the shared header | Show the deployed build and link to the repository. |
| [S18](steps/S18-ui-redesign-preview.md) | Interactive UI redesign preview | Get design approval using the offline mockup and sample data. |
| [S19](steps/S19-ui-redesign-integration.md) | Approved redesign in Vue | Integrate the navigation, settings, and responsive screens, then verify the existing workflows before a beta. |
| [S20](steps/S20-ui-mockup-polish.md) | Visual alignment with the approved mockup | Refine the deployed dashboard, inspector, and supporting pages based on desktop and mobile review. |
| [S21](steps/S21-settings-language.md) | Language preference in Settings | Move the selector beside Appearance and verify that the saved choice applies throughout the app. |
| [S22](steps/S22-save-location-browser.md) | Save location editor and folder browser | Help users inspect qBittorrent directories and select or propose a save path before rechecking. |
| [S23](steps/S23-torrent-management.md) | Stop and remove torrents | Let users manage existing torrents from details and preserve downloaded data when removing them. |
| [S24](steps/S24-documentation.md) | Documentation navigation and consistency | Separate user guides, contracts and implementation history and check their links. |
| [S25](steps/S25-documentation-maintenance.md) | Documentation maintenance | Assign review responsibilities and flag missing guide updates on pull requests. |
| [S26](steps/S26-milestone-workflow.md) | Milestone development and release process | Connect issue selection, functional approval, integration, beta testing and stable publication. |
| [S27](steps/S27-pr-images.md) | Pull request images | Build the tested PR head for two platforms and publish a verified preview. |
| [S28](steps/S28-pr-cleanup.md) | Pull request image cleanup | Retire only owned preview versions on replacement or closure. |
| [S29](steps/S29-project-board.md) | GitHub Projects board | Track issues through the six milestone states. |
| [S30](steps/S30-branch-protection.md) | Permanent branch protection | Require pull requests, resolved discussions and CI on both permanent branches. |
| [S31](steps/S31-image-retention.md) | Container image retention | Define retention and verify the limits of automated deletion. |
| [S32](steps/S32-persistent-logging.md) | Persistent logs | Reconstruct add operations across restarts and inspect filtered events in the read-only viewer. |
| [S33](steps/S33-bulk-actions.md) | Multiple torrent selection and bulk actions | Review a fixed selection and follow persistent stop, removal and move-and-recheck operations. |

The original sequence allowed S10 to start after S03. Dashboard work followed S04. S09 used the check workflow from S07 and the path handling established during S08. Consult the tracker for current dependencies.

## Requirement coverage

This table mirrors explicit feature and use case assignments in the tracker. Dependencies are separate. For example, S09 depends on S07 for the check workflow. S13, S17, S21, S24 and S25 through S31 have no direct requirement assignments. The last column records support for a use case beyond the feature assignments. S23 also references UC-03.

| Feature and use case | Actors | Primary implementation | Supporting work | Additional use case support |
| --- | --- | --- | --- | --- |
| F-01 / UC-01 connection | A-02, A-03 | S02 | S01, S03, S04, S12, S15, S16, S19 | — |
| F-02 / UC-02 dashboard | A-01, A-03 | S05 | S03, S04, S12, S16, S18, S19, S20, S23, S33, S34, S35 | — |
| F-03 / UC-03 addition | A-01, A-03 | S06 | S01, S03, S04, S12, S16, S18, S19, S20, S32, S36, S37, S38 | S23 |
| F-04 / UC-04 renaming | A-01, A-03 | S08 | S01, S03, S04, S12, S16, S19, S20 | — |
| F-05 / UC-05 reseeding | A-01, A-03 | S09 | S01, S03, S04, S12, S16, S19, S20, S22, S33 | — |
| F-06 / UC-06 recheck | A-01, A-03 | S07 | S01, S03, S04, S12, S16, S18, S19, S20, S33 | — |
| F-07 / UC-07 media tasks | A-01 | S10, S11, S14 | S03, S04, S12, S15, S16, S18, S19, S20 | — |

## Verification approach

Use isolated adapter responses for error and state sequences, FastAPI boundary checks for route behavior, and browser walkthroughs for user flows. Exercise file and location operations against disposable torrent data on a test qBittorrent instance. The tests added during implementation should cover the specific regressions and failure modes listed in each step.

Verification covers empty data, upstream failures, stale responses, duplicate submissions, missing torrents, partial completion, and persisted data after restart. Record the exact supported Python, qBittorrent, Web API, and wrapper versions in S01 and repeat the integrated workflows against that combination in S12.

## Completion criteria

- Each of the seven use cases has passing acceptance evidence through its normal browser entry point.
- Configuration and upstream failures are visible, and accepted asynchronous requests have distinguishable progress and outcomes.
- File and folder operations are performed by qBittorrent, and renamed or reused complete data can still be located for seeding.
- Media tasks retain saved values across page reloads and service restarts and remain available while qBittorrent is offline.
- A clean installation can run the single FastAPI service using the documented commands and configuration.
- Tracker statuses, step records, technical decisions, and product documentation agree with the delivered behavior.

Multiple-instance management, additional torrent clients, bulk actions, external metadata, and automation are recorded as potential extensions in the product specification. Add development steps when those capabilities enter the requested scope. [Potential extensions](../product/features.md#potential-extensions)
