---
name: Bug report
about: Report reproducible behavior with sanitized examples
title: ''
labels: ''
assignees: ''
---

For security issues use the private reporting guidance in SECURITY.md. Remove credentials, hostnames, private paths, magnet links and personal torrent data from all evidence.

## What happened?

Describe the actual and expected behavior. Include a feature or use case ID if known.

## Reproduction

1. Starting state and relevant settings
2. Actions with synthetic data
3. Result and whether it persists after refresh

## Environment

- Manager version from `/api/version` or source commit
- Compose image tag or local Python version
- qBittorrent and Web API versions if relevant
- OS, browser and screen size for UI issues

## Evidence

Include redacted logs, an error message or a screenshot when useful.

## Resolution criteria

Maintainer and contributor to complete during triage. Record priority (P0–P3), owner, target milestone and any affected beta or PR revision.

- [ ] Repeating the reproduction steps now gives the expected result.
- [ ] A regression test or documented walkthrough covers the failure and the related normal workflow.
