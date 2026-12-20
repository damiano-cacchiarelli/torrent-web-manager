# Development guide

[Documentation home](../README.md) · [Contributing](../../CONTRIBUTING.md) · [Agent instructions](../../AGENTS.md)

Start with [local setup](../user/getting-started.md#local-python) and [run the checks](testing.md). The [architecture](architecture.md) describes the current service. Use [product requirements](../product/README.md) to check intended behavior.

**Testing `develop` with Docker Compose.** For [isolated previews](preview-environments.md#start-and-verify), select the full image name with `TWM_PREVIEW_IMAGE`. The [standard Compose file](../../compose.yaml) uses `TWM_IMAGE_TAG` and defaults to `latest`. On a dedicated test installation, set `TWM_IMAGE_TAG=dev` or pin `sha-<full-commit>` and repeat the [pull and startup steps](../user/getting-started.md#docker-compose).

| Change | Read first |
| --- | --- |
| Plan and deliver a milestone | [Development workflow](development-workflow.md) and [milestone template](../planning/templates/milestone.md) |
| Configure the board and branch rules | [GitHub setup](github.md) |
| Test a feature before merging | [Isolated previews](preview-environments.md) |
| Documentation impact on any change | [Maintenance policy and completion checklist](documentation.md) |
| Requests or responses | [API reference](api.md) and [client compatibility](decisions/D-02.md) |
| Screens and interactions | [Interface guide](ui-guide.md) and [user workflows](../user/README.md) |
| Translations | [Adding a language](internationalization.md#adding-a-language) |
| Persistence | [Storage decision](decisions/D-06.md) and [recovery procedure](../user/backup-restore.md) |
| Technical trade-offs | [Decision records](decisions/README.md) |
| Images and version tags | [Release procedures](releases.md) |
| Existing work or new tracked changes | [Planning guide](../planning/README.md), [tracker](../planning/tracker.json) and [coverage](../planning/plan.md#requirement-coverage) |

The [approved mockup](previews/ui-redesign.html) shows the navigation and settings used in the [Vue integration](../planning/steps/S19-ui-redesign-integration.md). The [Italian prototype](previews/torrent-workbench.html) records the original design exploration. Open either file locally to interact with simulated data. For current controls, consult the interface guide and the running application.
