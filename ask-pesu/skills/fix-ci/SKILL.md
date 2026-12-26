---
name: fix-ci
description: Diagnose and fix a failing GitHub Actions check on an ask-pesu PR or on dev - validate-pr-origin, pre-commit-checks, contract, frontend, Docker Container Build, Deploy API to Dev, Update agent skills - by reading the log, reproducing locally and fixing the cause without weakening the check. Use whenever a check is red.
---

# Fixing CI

```bash
gh pr checks <n> --repo pesu-dev/ask-pesu
gh run view <run-id> --repo pesu-dev/ask-pesu --log-failed | head -150
gh run list --repo pesu-dev/ask-pesu --branch dev --limit 10        # is dev red too?
```

Read the first real error, not the last line. The checks are described in
`.agents/pesudev-skills/ask-pesu/docs/ci-cd.md`.

## By check

| Check                                      | Usual causes                                                                                    | Fix                                                                                                                                   |
| ------------------------------------------ | ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `validate-pr-origin`                       | A fork, a head of `dev` or `main`, or a base other than `dev`                                   | Push the commits to a new branch of `pesu-dev/ask-pesu` and open a new PR. For the base: `gh pr edit <n> --base dev`, then push again |
| `pre-commit-checks`: ruff                  | Lint or format. Often a missing docstring or annotation                                         | `uv run pre-commit run --all-files`, and commit what it changed                                                                       |
| `pre-commit-checks`: check markdown links  | A moved file or a renamed heading                                                               | `uv run python scripts/check_links.py` names the file and line                                                                        |
| `pre-commit-checks`: sync-agents           | `.github/agents/` differs from the roles                                                        | `git submodule update --init`, then `uv run python scripts/sync_agents.py`, and commit                                                |
| `contract`: authored exactly once          | A second copy of a shared file is tracked                                                       | `git rm --cached` the copy                                                                                                            |
| `contract`: requirements.txt still matches | `pyproject.toml` changed without a recompile, or without `--group cpu`                          | The compile command in `update-dependencies`                                                                                          |
| `contract`: files that must agree          | One side of a pair changed                                                                      | `uv run python scripts/check_duplication.py` names the pair. Change the other side                                                    |
| `contract`: the deploy vendoring           | A file missing from a Space's tree                                                              | `.github/actions/deploy-space/action.yml` and `contract.yaml` list the same files                                                     |
| `frontend`                                 | A type error, or a test                                                                         | `npm ci`, `npm run typecheck`, `npm test` in `services/api/frontend`                                                                  |
| Docker Container Build (after a merge)     | A dependency or Dockerfile problem. A startup check. Qdrant, Hugging Face or Reddit unavailable | The last lines of the container's log decide which. Build it locally (`run-locally`)                                                  |
| Deploy API to Dev                          | `HF_TOKEN` expired, or Hugging Face unavailable                                                 | A maintainer's                                                                                                                        |
| Update agent skills                        | It says why it did not merge                                                                    | "Skills updates" in `.agents/pesudev-skills/ask-pesu/docs/ci-cd.md`                                                                   |

Unpinned tools can change a result without a change in the repository: a new uv can compile
`requirements.txt` differently. If `dev` fails in the same way, it is not your PR. Say so, with the
run as evidence, and fix it in a separate PR if asked.

## Then

Fix it on the PR's branch, run the same command locally, and push. For a runner or network failure,
ask for a re-run, or run `gh run rerun <run-id> --repo pesu-dev/ask-pesu --failed` once.

## Never

Edit a workflow, a check script or the ruff settings to get past a failure, use `--no-verify`, or
start a deploy to "see if it works". If the check itself is wrong, say so and leave it to a
maintainer; once they have decided, `change-workflow`. After three attempts at one failure, stop and
report the log lines.
