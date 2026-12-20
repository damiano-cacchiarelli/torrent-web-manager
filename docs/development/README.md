# Development guide

[Documentation home](../README.md) · [Contributing](../../CONTRIBUTING.md) · [Agent instructions](../../AGENTS.md)

Start with [local setup](../user/getting-started.md#local-python) and [run the checks](testing.md). The [architecture](architecture.md) describes the current service. Use [product requirements](../product/README.md) to check intended behavior.

**Testing `develop` with Docker Compose.** Compose defaults to the stable image (`latest`). Set `TWM_IMAGE_TAG=dev` in `.env` for the latest published build of `develop`. To match a specific published commit, use `sha-` followed by its full commit hash. Then repeat the [Compose pull and startup steps](../user/getting-started.md#docker-compose).

| Change | Read first |
| --- | --- |
| Documentation impact on any change | [Maintenance policy and completion checklist](documentation.md) |
| Requests or responses | [API reference](api.md) and [client compatibility](decisions/D-02.md) |
| Screens and interactions | [Interface guide](ui-guide.md) and [user workflows](../user/README.md) |
| Translations | [Adding a language](internationalization.md#adding-a-language) |
| Persistence | [Storage decision](decisions/D-06.md) and [recovery procedure](../user/backup-restore.md) |
| Technical trade-offs | [Decision records](decisions/README.md) |
| Images and version tags | [Release procedures](releases.md) |
| Existing work or new tracked changes | [Planning guide](../planning/README.md), [tracker](../planning/tracker.json) and [coverage](../planning/plan.md#requirement-coverage) |

The [approved mockup](previews/ui-redesign.html) shows the navigation and settings used in the [Vue integration](../planning/steps/S19-ui-redesign-integration.md). The [Italian prototype](previews/torrent-workbench.html) records the original design exploration. Open either file locally to interact with simulated data. For current controls, consult the interface guide and the running application.
