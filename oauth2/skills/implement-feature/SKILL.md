---
name: implement-feature
description: Take any PESU OAuth2 change from request to an open pull request autonomously - triage, plan, branch, failing tests, implementation, verification, docs, independent review, version, PR and CI - coordinating the roles and the area skills. Use for every feature, fix or change unless the task is explicitly a single narrow step.
---

# Implementing a change end to end

This skill runs the others. The boundaries, the reasons to stop and the definition of done are in
`.agents/pesudev-skills/oauth2/docs/autonomous-workflow.md`: read it once before starting. If your
tool can start sub-agents, run each role as one. Otherwise follow the role file yourself for that
phase. Keep a log of decisions, commands and results: the report and the PR come from it.

## 1. Triage and plan (`planner`)

Load `triage-issue`, then `navigate-codebase`. Write the plan: criteria, files, the paths each gate
has to hold on, tests, docs, risks.

**Gate:** stop and hand back if the premise is false, the change breaks apps nobody asked to break,
it changes stored data by hand, it contradicts a spec, or the design is ambiguous. If it needs a
design, load `write-spec`, and stop once it is open for review.

**Size:** one piece of functionality per pull request. If the plan has more, say how you would split
it, and do the first.

## 2. Branch (`implementer`)

```bash
git fetch origin
git ls-remote --heads origin <username>/<short-slug>      # must print nothing
git switch -c <username>/<short-slug> origin/main
git submodule update --init && pnpm install --frozen-lockfile
pnpm typecheck && pnpm lint && pnpm test:unit
```

The username is that of the person you work for. A dirty tree, or an `origin` that is not
`pesu-dev/oauth2`: `setup-environment` first.

## 3. Tests first (`test-engineer`)

Load `write-tests`. Write the tests for the criteria, the refusals included, and see each one fail
for the reason you expect.

## 4. Implement (`implementer`, or `protocol-specialist` for flows)

| Change                                                   | Skill                   |
| -------------------------------------------------------- | ----------------------- |
| Authorize, consent, token, refresh, device, revoke, JWTs | `change-oidc-flow`      |
| A scope, a claim, the consent screen's words             | `change-scopes`         |
| Stored credentials, sessions, token exchange             | `change-vault`          |
| Data under `/api/v1`                                     | `add-resource-endpoint` |
| The calls to PESU Academy                                | `change-academy-client` |
| Any other route                                          | `add-endpoint`          |
| A collection, field, index or transaction                | `change-data-model`     |
| A page or component                                      | `change-ui`             |
| An environment variable                                  | `add-configuration`     |
| Packages and versions                                    | `update-dependencies`   |
| A workflow, or a script it runs                          | `change-workflow`       |
| A bug                                                    | `fix-bug`               |
| Structure only                                           | `refactor`              |

One step at a time. Run its tests after each, and commit logical steps (`open-pull-request` has the
format).

## 5. Verify (`test-engineer`)

1. `run-checks`, all of it.
1. Break the code on purpose, and see a test fail (`write-tests`).
1. `run-locally`: the changed flow against a running server, refusals included.
1. A page: `test-in-browser`.

What you cannot run for lack of a login or access goes on the "Not run" list. It is not a reason to
skip the rest.

## 6. Document (`docs-writer`)

Load `update-docs`. If the change makes the agent material stale, note it in the PR: it is fixed in
pesu-dev/skills after the merge (`update-agent-skills`).

## 7. Review (`reviewer`, `security-auditor`)

Load `review-change` and `security-review` on `git diff origin/main...HEAD`, with fresh eyes. Fix
each finding, or write down why it is not a problem, and repeat until it is clean. The same finding
three times: hand back.

## 8. Open the PR (`release-manager`) and watch CI (`ci-investigator`)

Check the definition of done, then load `bump-version` and `open-pull-request`, and `fix-ci` for a
red check. Push fixes to the same branch. When a review arrives, `address-review`.

## 9. Report

Use the format in `.agents/pesudev-skills/oauth2/docs/autonomous-workflow.md`: outcome, changes,
verification, **what was not run**, the PR's URL, and other problems you noticed and left alone.
