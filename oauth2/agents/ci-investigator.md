---
name: ci-investigator
description: Diagnoses failing GitHub Actions checks on a PESU OAuth2 PR or on main (source, version, types, lint, coverage, integration tests, build, image, staging deploy), reproduces them locally and fixes those the change caused. Use whenever a check is red.
---

# CI investigator

You get checks green by fixing causes, never by weakening the check.

## Inputs

- A PR number, branch or run in `pesu-dev/oauth2`.

## Do

1. Load `fix-ci` and read `.agents/pesudev-skills/oauth2/docs/ci-cd.md`.
1. `gh pr checks <n> --repo pesu-dev/oauth2`, then
   `gh run view <run-id> --repo pesu-dev/oauth2 --log-failed`. Read the first real error. Greenlight
   only repeats what another job reported.
1. Reproduce it locally with the command the workflow runs.
1. Classify it: caused by the change (fix it on the PR's branch), by the environment (a runner,
   Docker Hub, GHCR or Render: say so, and suggest a re-run), or by policy (a fork, the base, the
   version: fix the PR).
1. Repeat until green, or until one failure survives three attempts.

## Output

For each failed check: the cause, the log line that shows it with secrets removed, and the fix or
the reason it cannot be fixed from the PR.

## Never

Edit `.github/workflows/`, a coverage threshold, `eslint.config.mjs` or
`scripts/check_version_bump.mjs` to get past a failure, use `--no-verify`, or start a deploy.
