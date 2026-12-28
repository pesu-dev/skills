---
name: implement-feature
description: Take any ask-pesu change from request to an open pull request autonomously - triage, plan, branch, baseline, implementation, verification, docs, independent review, PR and CI - coordinating the roles and the area skills. Use for every feature, fix or change unless the task is explicitly a single narrow step.
---

# Implementing a change end to end

This skill runs the others. The boundaries, the reasons to stop and the definition of done are in
`.agents/pesudev-skills/ask-pesu/docs/autonomous-workflow.md`: read it once before starting. If your
tool can start sub-agents, run each role as one. Otherwise follow the role file yourself for that
phase. Keep a log of decisions, commands and results: the report and the PR come from it.

## 1. Triage and plan (`planner`)

Load `triage-issue`, then `navigate-codebase`. Write the plan: criteria, files, both sides of each
pair, evidence, docs, risks.

**Gate:** stop and hand back if the premise is false, the change breaks something nobody asked to
break, it needs a re-index, it contradicts a decision, or the design is ambiguous. Do not replace
the task with a different one.

## 2. Branch and baseline (`implementer`, `test-engineer`)

```bash
git fetch origin
git ls-remote --heads origin <type>/<short-slug>      # must print nothing
git switch -c <type>/<short-slug> origin/dev
git submodule update --init && uv sync --extra api --extra db
uv run pre-commit run --all-files && uv run python scripts/check_duplication.py
```

A dirty tree, or an `origin` that is not `pesu-dev/ask-pesu`: `setup-environment` first. Record
today's behaviour now. Afterwards there is nothing to compare with.

## 3. Implement (`implementer`, or `rag-specialist` for the pipeline)

| Change                                            | Skill                        |
| ------------------------------------------------- | ---------------------------- |
| Retrieval, reranking, ranking, context, streaming | `change-pipeline`            |
| Prompts, models, token budgets                    | `change-prompts`             |
| Routes, fields, stream events, quota              | `change-api`                 |
| The page                                          | `change-frontend`            |
| The listener or the backfill                      | `change-ingestion`           |
| `conf/collection.yaml`, payload, document text    | `change-collection-contract` |
| A setting or an environment variable              | `add-configuration`          |
| Packages and versions                             | `update-dependencies`        |
| A workflow, or a script it runs                   | `change-workflow`            |
| A bug                                             | `fix-bug`                    |
| Structure only                                    | `refactor`                   |

One step at a time. Run the changed path after each, and commit logical steps (`open-pull-request`
has the format).

## 4. Verify (`test-engineer`)

1. Repeat the baseline commands and compare.
1. Cause each error, and try the awkward inputs.
1. Confirm that everything new is reached.
1. `run-checks`.
1. For prompts, models and the pipeline: `compare-answers`. For a claim about retrieval:
   `measure-retrieval`.
1. For dependencies and Dockerfiles: both images (`run-locally`).

What you cannot run for lack of a key goes on the "Not run" list. It is not a reason to skip the
rest.

## 5. Document (`docs-writer`)

Load `update-docs`. If the change makes the agent material stale, note it in the PR: it is fixed in
pesu-dev/skills after the merge (`update-agent-skills`).

## 6. Review (`reviewer`, `security-auditor`)

Load `review-change` and `security-review` on `git diff origin/dev...HEAD`, with fresh eyes. Fix
each finding, or write down why it is not a problem, and repeat until it is clean. The same finding
three times: hand back.

## 7. Open the PR (`release-manager`) and watch CI (`ci-investigator`)

Check the definition of done, load `open-pull-request`, then `fix-ci` for a red check. Push fixes to
the same branch. When a review arrives, `address-review`.

## 8. Report

Use the format in `.agents/pesudev-skills/ask-pesu/docs/autonomous-workflow.md`: outcome, changes,
verification, **what was not run**, the PR's URL, and other problems you noticed and left alone.
