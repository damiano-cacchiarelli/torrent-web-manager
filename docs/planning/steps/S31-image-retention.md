# S31 Container image retention

## Goal

Define retention and verify the limits of automated deletion.

## Implementation tasks

- [x] Define the retention period and owner of each image channel.
- [x] Document safe deletion, recovery and manual review of storage.
- [x] Confirm that the controller excludes shared, unowned and untagged versions.

## Implementation record

- **Changed files** — The [retention policy](../../development/releases.md#image-retention) and [cleanup procedure](../../development/preview-environments.md#cleanup) describe the behavior of S27 and S28.
- **Decisions** — Keep numbered releases and development SHA tags indefinitely for rollback and reproducibility. Review storage quarterly. Retire only identifiable preview indexes automatically. Set the temporary Actions archive lifetime to one day.
- **Validation** — Compared the rules with `.github/scripts/publish.py`, `.github/scripts/preview.py` and the workflow. The [preview tests](../../../tests/test_preview.py) reject unrelated and shared tags. The policy does not rely on bulk deletion or a registry-wide expiration setting.
- **Limitations** — The integration cannot inspect package permissions. Hosted deletion verification remains part of the rollout described in S28.
- **Next action** — No additional retention work scheduled. Check S29 and S30 for outstanding administration.

### Work history

- 2026-12-20 — Recorded retention rules without deleting historical versions.
