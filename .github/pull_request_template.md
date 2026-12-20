## Change and scope

Link the issue, target milestone and relevant feature, use case or step IDs. Describe the user impact, target branch and exclusions. Use closing keywords only for issues resolved by this change. For a release, link the milestone and approved candidate.

## Type

- [ ] Bug fix
- [ ] New feature
- [ ] Refactor
- [ ] Documentation
- [ ] Release
- [ ] Other

## Verification

List local commands, results, CI runs and skipped checks with reasons. Include only sanitized evidence.

## Functional acceptance

Keep a feature PR in draft while testing. Follow `docs/development/preview-environments.md`. For documentation-only changes, describe the procedure reviewed and explain why a preview is unnecessary.

- Tested head SHA, image version or digest, and environment
- Steps, expected and actual results, including failure or cancellation
- Maintainer decision, date and evidence link
- Changes since acceptance and retest results, if applicable

## Documentation impact

Which readers and guides are affected? List the updated pages and how you checked them.
<!-- Follow docs/development/documentation.md. For each area that needs no update, explain why on a separate line outside this comment. Replace AREA with the key shown in the warning.
Docs-exception[AREA]: <reason>
-->

## Before merge

- [ ] Scope and target branch confirmed. Milestone assigned before merge.
- [ ] Applicable acceptance criteria verified on the proposed revision.
- [ ] Final review and required CI checks passed. Skipped checks explained.
- [ ] Documentation, warnings, exceptions and tracked work records reviewed.
- [ ] Changelog, compatibility, upgrade and recovery guidance updated where applicable.
- [ ] Evidence contains no credentials, private paths or personal torrent data.
- [ ] Maintainer authorized the merge.
