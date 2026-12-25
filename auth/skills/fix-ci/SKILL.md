---
name: fix-ci
description: Diagnose and fix failing GitHub Actions checks on a pesu-auth PR or branch - the CI Checks jobs (PR source checker, Pre-commit hooks, Test suite & coverage, Build image on PR, Container security & smoke test, Version check, Greenlight) and Assigned to issue - by reading the failed logs, reproducing locally and fixing the cause without weakening any check. Use whenever a check is red.
---

# Fixing CI

Workflow reference: `.agents/pesudev-skills/auth/docs/ci-cd.md`.

## 1. Find the failure

```bash
gh pr checks <n> --repo pesu-dev/auth
gh run list --repo pesu-dev/auth --branch <branch> --limit 5      # runs on the PR's head
gh run view <run-id> --repo pesu-dev/auth --log-failed | head -200
```

*Greenlight - CI checks* only collects the other jobs' results: find the job that actually failed.
Read the first real error in its log, not the summary at the bottom. Redact anything sensitive
before quoting logs.

## 2. Diagnose by job

| Job                                                              | Typical causes                                                                                                                                                                                                                                                                                                                                                          | Reproduce and fix                                                                                                                                                                                                                                                                                                               |
| ---------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **PR source checker**                                            | The PR comes from a fork, its head branch is `dev` or `main`, or it targets something other than `dev`                                                                                                                                                                                                                                                                  | Fix the PR: a PR's head cannot be changed, so for a fork or a `dev`/`main` head push the commits to a new branch of `pesu-dev/auth` and open a new PR from it (close the old one); for a wrong base, `gh pr edit <n> --repo pesu-dev/auth --base dev`                                                                           |
| **Pre-commit hooks**                                             | ruff lint or format, mdformat rewrote a Markdown file, trailing whitespace or EOF, mypy (an annotation that is not true, or a stub missing for a new package), `uv-lock` (the lock no longer matches `pyproject.toml`), `name-tests-test`, `debug-statements`, broken links                                                                                             | `uv run pre-commit run --all-files`; commit what the fixers changed; `uv lock` for a stale lock; `uv run --all-groups mypy` for mypy alone. CI runs every hook but `pytest` here                                                                                                                                                |
| **Pre-commit hooks: `sync-agents`**                              | `.github/agents/` no longer matches the roles in `.agents/pesudev-skills/auth/agents/`: usually a submodule bump that changed a role's frontmatter, or someone edited a wrapper by hand                                                                                                                                                                                 | On your own PR: `uv run python scripts/sync_agents.py` and commit the regenerated `.github/agents/`. If it says the submodule is missing, run `git submodule update --init` first. On the Update agent skills workflow's PR do not push to its branch: follow "Submodule bumps" in `.agents/pesudev-skills/auth/docs/ci-cd.md`  |
| **Pre-commit hooks: `export-openapi`**                           | `openapi.json` no longer matches the app's schema: a route, model, example or description changed, or a FastAPI or pydantic upgrade changed what they generate. `test_the_committed_schema_is_current` fails with it                                                                                                                                                    | `uv run python scripts/export_openapi.py`, check that the diff shows only what the PR means to change, and commit `openapi.json`                                                                                                                                                                                                |
| **Test suite & coverage**                                        | A failing test, or coverage below 100% (line or branch). The live tests run here too (not on Dependabot's PRs): a field mismatch usually means PESU's API changed or a `TEST_*` secret is stale. The shape test (`tests/functional/test_upstream_shape_functional.py`) names the key paths of PESU's responses that no longer match the payloads in `tests/conftest.py` | `uv run python scripts/run_tests.py`; read the `Missing` column and cover those lines and branches. For a shape failure, see `update-scraper`                                                                                                                                                                                   |
| **Build image on PR**                                            | The image does not build: the lock is out of date (`uv sync --locked` refuses it), or a runtime file outside `app/` is not copied                                                                                                                                                                                                                                       | `docker build . --tag pesu-auth-test`                                                                                                                                                                                                                                                                                           |
| **Container security & smoke test**                              | The container does not run as UID 10001, does not answer `/health` within 60 seconds (a startup crash, such as an import error), or Docker does not report it `healthy` within another 60 (the image's `HEALTHCHECK` probes `/health` on `PORT`, default 5000)                                                                                                          | the Docker steps in `run-locally`; the job prints `docker logs`, which shows the startup error                                                                                                                                                                                                                                  |
| **Version check**                                                | The version did not go up by exactly one step from the base (unchanged, skipped one, or not reset to its right), or `uv.lock` was not updated. A PR by Update agent skills needs no bump only while it changes nothing outside `.agents/` and `.github/`, and on a push to `dev` whose pull request the job cannot find, a bump is required                             | `bump-version` (includes the exact local command)                                                                                                                                                                                                                                                                               |
| **Assigned to issue** (its own workflow, `assignment_check.yml`) | The PR closes no issue, or its author is not assigned to every issue it closes. Maintainers and bots are exempt                                                                                                                                                                                                                                                         | Write `Closes #<n>` (or `Fixes #<n>`) in the description, for an issue the author is assigned to; a maintainer assigns it. Assigning, or linking the issue in the sidebar, does not re-run the check: edit the description or `gh run rerun <run-id> --repo pesu-dev/auth`. Never link an unrelated issue just to turn it green |

Failures in `tests/functional/` or `tests/integration/` with connection errors or timeouts usually
mean PESU Academy was unreachable from the runner. Rerun once:
`gh run rerun <run-id> --repo pesu-dev/auth --failed` (needs permission on the repo; if you lack it,
push an empty change only if the human agrees, or report it).

## 3. Fix and push

Fix on the PR branch, commit with the right type (`style:`, `fix:`, `test:`, `chore:`), run
`uv run pre-commit run --all-files` locally, push the branch. Checks re-run automatically.

## Never

Edit `.github/workflows/*`, `.pre-commit-config.yaml`, the coverage gate or ruff configuration to
make a failure go away; skip hooks with `--no-verify`; mark tests `skip`/`xfail` to get green. If a
check itself is wrong, say so in the report and leave the decision to a maintainer.

Three attempts on the same failure without progress → stop and report with the log excerpt.
