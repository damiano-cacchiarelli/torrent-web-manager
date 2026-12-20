# S25 Documentation maintenance and pull request review

## Goal

Keep operator and developer guidance current as changes land. Give authors a way to explain why an affected area needs no edits.

## Context at the start of this step

[S24](S24-documentation.md) checks links and planning consistency. Those checks cannot tell which guides a code change may affect.

## Implementation tasks

- [x] Define ownership, the completion checklist and a review schedule.
- [x] Connect agent instructions, contribution guidance, planning and pull request templates.
- [x] Compare pull request changes with expected documentation, including justified exceptions.

## Validation

Exercise the review script with representative Git histories and run the offline suite.

## Completion criteria

A change without matching guidance produces a warning for each affected area. An author can address each warning independently. Existing structural checks still run.

## Original implementation record

These checks describe commit `9e76cf1` on `feature/docs-review`, where this step was S17. The develop branch already uses that ID. The original implementation evidence is preserved below.

- **Changed files** — Added the [maintenance policy](../../development/documentation.md), guidance in AGENTS.md and CONTRIBUTING.md, planning and review templates, the pull request workflow, `docs_impact.py` and offline tests.
- **Documentation impact** — Authors now review the final diff, reviewers check exceptions and maintainers assess release notes and quarterly review issues. No application behavior changed.
- **Validation** — `python .github/scripts/check_docs.py` passed. The local impact check identified the documentation change and its matching guide. All 29 tests passed with `python -m unittest discover -s tests -v`. The seven new tests cover nine areas, unrelated edits, deleted guides, renames, untracked guides, scoped exceptions and diverging Git branches. Parsed the workflow YAML and simulated pull request events locally.
- **Decisions and deviations** — Missing guide edits produce advisory warnings. Structural checks remain independent. Reviewers assess the content and the reason for each exception.
- **Follow-up** — Review the path rules when adding new service components.
- **Next action at completion** — Verify annotations on the next GitHub pull request. No hosted Actions run was part of local validation.

### Work history

- 2026-12-19 — Implemented the policy, reviewer guidance and automated impact warnings on `feature/docs-review`.

## Adaptation to develop

- [x] Validate the review rules against the Vue application and the existing development records.

On 2026-12-20, adapted the review process to `develop` at `db886f0`. Updated the UI paths in `.github/scripts/docs_impact.py`, `tests/test_docs_impact.py` and `docs/development/documentation.md`. Added the structural check to `.github/workflows/checks.yml` alongside the existing Vue, Python, Chromium and container checks. Retained the advisory review in `.github/workflows/documentation.yml`.

- **Validation** — All 36 tests passed with `python -m unittest discover -s tests -v`. The workflow files parsed as YAML. The local review against `origin/develop` identified matching guides for documentation, configuration and testing with no missing-guide warnings.
- **Follow-up** — No local blocker. Verify the review annotations and reusable checks on the next pull request to `develop`.

### Branch and release guidance · 2026-12-20

- [x] Align `AGENTS.md` and `docs/development/documentation.md` on merging guides with the implementation through `develop` and `main`. Use Git tags for past releases. Document image selection in `docs/development/README.md`.
- **Validation** — The structural and impact checks passed. In a temporary Compose project, `docker compose config --images` resolved the default `latest`, the `dev` alias and the full commit tag from the publication script.
- **Next action** — Verify the guides against the milestone release commit before tagging.
