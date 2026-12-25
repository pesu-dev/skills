---
name: run-checks
description: Run every check ask-pesu's CI runs on a pull request, plus the ones it does not run (frontend build, OpenAPI, workflows, images), and report the results truthfully. Use before committing, before a PR, and to verify someone else's branch.
---

# Running the checks

## What CI requires

These do not depend on each other, so run them side by side:

```bash
uv run pre-commit run --all-files
uv run python scripts/check_duplication.py
(cd services/api/frontend && npm ci && npm run typecheck && npm test)      # frontend changes
```

`contract.yaml` also recompiles `requirements.txt`. Do the same after touching `pyproject.toml`
(`update-dependencies`).

A pre-commit hook that rewrites a file fails once, on purpose: look at what it changed, `git add` it
and run again.

## What CI does not run on a pull request

| You changed                        | Also run                                                                                               |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------ |
| The frontend                       | `npm run build`, and `npm run lint`: compare its count with `dev`'s, which is not zero                 |
| Routes, models or OpenAPI examples | The api with `ENV=test`, then `curl -s localhost:7860/openapi.json` and a look at `/docs`              |
| `services/api/app/rag.py`          | The changed functions (`.agents/pesudev-skills/ask-pesu/docs/verification.md`), then `compare-answers` |
| A workflow or action               | `uvx --from actionlint-py actionlint`                                                                  |
| Dependencies or a Dockerfile       | Both images (`run-locally`). The first build on `dev` is after the merge                               |
| A notebook                         | Clear its outputs, and check no path, key or question is left in it                                    |

## Reading the result

- `actionlint` does not know `client-id` and `queue` in `.github/workflows/update_skills.yaml` yet.
  Those three messages are not problems.
- `npm test` runs one placeholder. A pass says that vitest starts.
- `check_duplication.py` compares names and shapes, not meaning. What it cannot see is in
  `.agents/pesudev-skills/ask-pesu/docs/contracts.md`.
- Nothing here runs the pipeline. Passing checks are not evidence about an answer.

## Report

Each command with its result, then **Not run** with the reasons. A check that fails on `dev` too is
reported as such, with the evidence, not left out.
