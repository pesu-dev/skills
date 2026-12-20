---
name: setup-environment
description: Set up or repair a pesu-auth development environment - Python 3.14 via uv, dependency groups, .env test credentials, pre-commit hooks, the agent submodule, git remotes - and confirm it works with a baseline test run. Use on a fresh clone, a broken environment, or before starting any change.
---

# Setting up pesu-auth

Run everything from the repository root. The human version of these steps is the repository's
`docs/development.md`.

## 1. Check the checkout

```bash
git status                       # clean? which branch?
git remote -v                    # origin = pesu-dev/auth
git submodule update --init      # agent material in .agents/pesudev-skills
```

Pull requests come from branches of `pesu-dev/auth`, not forks. If `origin` is a fork (a clone made
before that change), re-point the remotes:

```bash
git remote rename origin fork        # keep it until its branches are merged or deleted
git remote rename upstream origin    # no upstream remote? git remote add origin https://github.com/pesu-dev/auth
git fetch origin
git branch -u origin/dev dev
```

## 2. Install

```bash
uv --version                     # install uv if missing: https://docs.astral.sh/uv/
uv sync --all-groups             # .venv with Python 3.14 and every group: dev and benchmark
```

`uv sync` downloads Python 3.14 itself if needed (`requires-python = ">=3.14"`). Never
`pip install` into the environment.

## 3. Credentials for live tests (optional)

```bash
test -f .env || cp .env.example .env
```

The `TEST_*` variables are one real PESU account: five sign-in variables, then one per profile
field, each documented in `.env.example`. If the human has not provided them, leave the
placeholders: the suite runs without them and reports that live tests were skipped. Never print or
commit `.env` (`.gitignore` already excludes it). `METRICS_TOKEN` should normally **not** be set in
`.env`; tests pin it off anyway.

## 4. Hooks

```bash
uv run pre-commit install
```

## 5. Baseline

```bash
uv run pytest tests/unit -q                 # offline, under a minute
uv run python scripts/run_tests.py          # full run with the coverage gate
```

Record the counts and coverage. If the baseline fails before you changed anything, stop and report
it: the problem is not yours to hide inside another change.

## Troubleshooting

| Symptom                                                                                                                   | Fix                                                                                                                                                                                                                                                                               |
| ------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `No interpreter found for Python >=3.14`                                                                                  | `uv python install 3.14`                                                                                                                                                                                                                                                          |
| Import errors for `httpx2`, `schemathesis` or `pandas`                                                                    | `uv sync --all-groups` (you are outside the venv, it is stale, or a group is missing)                                                                                                                                                                                             |
| `check-symlinks` fails, or `AGENTS.md` is a dangling link                                                                 | `git submodule update --init`                                                                                                                                                                                                                                                     |
| Integration or functional tests fail with connection errors                                                               | No internet access to pesuacademy.com; run `tests/unit` only and say so                                                                                                                                                                                                           |
| Many `/metrics` tests fail with 401                                                                                       | A `METRICS_TOKEN` is exported in your shell; `unset METRICS_TOKEN`                                                                                                                                                                                                                |
| Every `TestClient` test fails with `PESU_AUTH_ENVIRONMENT must be ...`                                                    | An invalid `PESU_AUTH_ENVIRONMENT` is in your shell or `.env` (the tests load it): `unset PESU_AUTH_ENVIRONMENT` and remove it from `.env`                                                                                                                                        |
| Every test errors at collection with `PESU_AUTH_... must be a whole number of at least ...`                               | A bad rate-limit setting is in your shell or `.env` (the tests load it, and `app/ratelimit.py` reads it at import): unset it and remove it from `.env`                                                                                                                            |
| `debug statements` fails with `Could not parse ast` and `multiple exception types must be parenthesized` on `app/pesu.py` | The hook's environment was built with a Python older than 3.14. Outside the project environment, pre-commit builds it with the first `python3` on `PATH`, which can be an older system or Homebrew Python. Commit with `uv run git commit`, which puts the project's Python first |
| Live tests fail with 401                                                                                                  | The `TEST_*` credentials are wrong or have changed; ask the human, do not retry                                                                                                                                                                                                   |
| `pre-commit` hook environments fail to build                                                                              | `uv run pre-commit clean && uv run pre-commit install`                                                                                                                                                                                                                            |
