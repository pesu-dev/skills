---
name: triage-issue
description: Turn a pesu-auth GitHub issue or a loosely worded request into a classified, reproducible problem with acceptance criteria and the right labels and next skill. Use at the start of work that begins from an issue, a bug report, a feature request or a user complaint.
---

# Triaging work for pesu-auth

This skill works from an issue or a request. To write a new issue, or to rewrite one that has gone
out of date, load `open-issue` instead.

## 1. Read the source

```bash
gh issue view <n> --repo pesu-dev/auth --comments
gh issue list --repo pesu-dev/auth --search "<keywords>" --state all   # duplicates?
gh pr list --repo pesu-dev/auth --search "<keywords>" --state all      # already being fixed?
gh issue view <n> --repo pesu-dev/auth --json assignees --jq '[.assignees[].login]'
gh api repos/pesu-dev/auth/issues/<n>/dependencies/blocked_by --jq '.[] | "#\(.number) \(.state) \(.title)"'
```

An issue blocked by one that is still open waits for it: say which, and stop before planning.

Implementation starts only on an issue the human you work for is assigned to, unless they are a
maintainer (`gh api repos/pesu-dev/auth/collaborators/<login>/permission --jq .role_name` prints
`admin` or `maintain`): the *Assigned to issue* check fails a PR otherwise. If they are not
assigned, say so and stop before writing any code; asking for the issue (a comment on it) and
assigning it are theirs and a maintainer's to do. A request with no issue needs one first
(`open-issue`, when the human asks).

## 2. Classify

| Type                       | Signals                                                                                          | Next skill                                                                                |
| -------------------------- | ------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------- |
| Bug                        | wrong status/body, 500, crash, leak                                                              | `fix-bug`                                                                                 |
| Upstream change            | 422s, unexpected 502s, sudden 401s for valid users, nulls where values were, parse-error metrics | `update-scraper` (via `diagnose-production` if in prod)                                   |
| Turned away                | 429s or 503s with `Retry-After`; "the API says too many requests"                                | `diagnose-production`; a limit change is `change-rate-limits` and a maintainer's decision |
| Feature: new route         | "add an endpoint"                                                                                | `add-endpoint`                                                                            |
| Feature: fields/validation | new request option, new response/profile field                                                   | `change-api-models`, `update-scraper`                                                     |
| Observability              | "we can't see X"                                                                                 | `add-metric`                                                                              |
| Dependencies/tooling       | upgrade, Python version, pre-commit                                                              | `update-dependencies`                                                                     |
| CI                         | a workflow fails or needs changing                                                               | `fix-ci`                                                                                  |
| Docs                       | README/Swagger wrong or missing                                                                  | `update-docs`                                                                             |
| Refactor                   | no behaviour change intended                                                                     | `refactor`                                                                                |
| Already done or overtaken  | `dev` already does what it asks, or a later change made it moot                                  | none: a closing comment for a maintainer (below)                                          |

Decide if it is **breaking** (`.agents/pesudev-skills/auth/docs/api-contract.md`). If it is and the request did not say so,
escalate before planning.

A request to add CORS, or to call the API from a browser on another site, is a policy question, not
a feature or a bug: pesu-auth sends no CORS headers on purpose
(`.agents/pesudev-skills/auth/docs/security.md`, "Cross-origin browser calls"). Point the requester
to the README section "Calling pesu-auth from a web app", and leave any change to a maintainer.

An issue can be done already, or overtaken by a later change, without anyone closing it. Check `dev`
before planning: the code, `git log -S '<name>' origin/dev`, and the merged PRs that mention it
(`gh pr list --repo pesu-dev/auth --state merged --search "<keywords>"`). If it is done, implement
nothing. Draft a closing comment instead, and hand it to the human: what did it (the PR or
commit), where `dev` does it now (paths, or the workflow and its inputs), how you checked it today
and on which version, and what would mean it is not done ("reopen it if …"). Closing it is a
maintainer's (`open-issue`).

## 3. Reproduce (bugs)

Reproduce against a local instance (`run-locally`) or with a failing test. For production-only
symptoms, use `diagnose-production`. Record exact inputs (redact credentials) and the observed vs
expected output. If it does not reproduce, say so with what you tried.

## 4. Write acceptance criteria

Observable, testable statements, each of which will become a test:

```markdown
- [ ] POST /authenticate with {"fields": []} returns 400 with message containing "Fields must be a non-empty list"
- [ ] /metrics?fmt=json includes "fooTotal", counted once per ...
```

## 5. Labels and the board (suggest, do not apply unless you are a maintainer)

From `.github/CONTRIBUTING.md`: `bug`, `enhancement`, `documentation`, `question`, `tests and ci/cd`,
`authentication`, `pesuacademy`, `student profile`, `api`, `good first issue`, `help wanted`, and on
every issue exactly one of `frontend` (the API Explorer page) and `backend` (everything else). Only
labels that exist can be applied (`gh label list --repo pesu-dev/auth`).

Every issue is also on the organisation's project board, PESU Dev Megaboard. Check both, and say
what is missing (`open-issue`, section 7, has the command that adds an issue):

```bash
gh issue view <n> --repo pesu-dev/auth --json labels,projectItems
```

No project items can also mean that the token lacks the `project` scope (`gh auth status` lists its
scopes). Then say that you could not check the board, not that the issue is missing from it.

## Output

Problem statement, type, breaking yes/no, reproduction (or why not), acceptance criteria, suggested
labels, whether the issue is on the board, and the next skill to load; or, for an issue that is
already done, the evidence and the draft closing comment.
