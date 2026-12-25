---
name: prepare-release
description: Prepare a pesu-auth production release for the maintainer who runs it - what dev would release since the last one, the checks Deploy to Production makes, settings production needs first, what changes for callers and operators - and check production once the release is out. Read-only; never starts, approves or edits a deploy or a release.
---

# Preparing a release

A maintainer releases pesu-auth: they start Deploy to Production on `dev`, and a reviewer of the
`promote-gate` environment approves it ("Deployment flow" in
`.agents/pesudev-skills/auth/docs/ci-cd.md`). The release is `dev`'s latest commit, with everything
merged since the last release, however many versions that spans. This skill gathers what the
maintainer needs to decide, and checks production afterwards. It changes nothing.

## 1. What would be released

```bash
git fetch origin --tags
gh release list --repo pesu-dev/auth --limit 1                   # the last release
git show origin/main:pyproject.toml | grep -m1 '^version'        # what production runs
git show origin/dev:pyproject.toml | grep -m1 '^version'         # what would be released
git log --oneline origin/main..origin/dev                        # every change in between
curl -s https://pesuauth.onrender.com/health                     # production's version, as it reports it
gh run list --repo pesu-dev/auth --workflow deploy_prod.yml --limit 1
```

`main` is moved only by a release, so `origin/main..origin/dev` is what this release adds, unless
the last run failed after its deploy: then production runs a newer commit than `main`, and
`/health` says which version. Read the pull request behind each commit
(`gh pr view <n> --repo pesu-dev/auth`), not only its title.

## 2. Before the release

| Check                                                  | How                                                                                                   | If not                                                        |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| CI Checks passed on `dev`'s latest commit, on its push | `gh run list --repo pesu-dev/auth --workflow ci_checks.yml --branch dev --event push --limit 1`       | The workflow refuses to deploy; `fix-ci`                      |
| `dev`'s version is newer than the last `v*` tag        | Section 1                                                                                             | The workflow refuses; every PR bumps, so ask what went wrong  |
| Staging runs that commit, and it works                 | `/health` on `https://pesuauth-dev.onrender.com` reports `dev`'s version; the smoke tests (section 4) | The maintainer validates staging before releasing             |
| Production has every setting the new code needs        | `git diff origin/main origin/dev -- .env.example docs/deployment.md`                                  | The maintainer sets it on pesuauth first, or the deploy fails |
| A breaking change came with a major version            | The versions in section 1, and the PRs' Type of Change                                                | Stop and tell the maintainer before anything is released      |

A missing setting that the new code requires fails the deploy, not the app later: the app refuses
to start in `production` without `PESU_AUTH_TRUSTED_PROXIES`, for one, and the workflow then
redeploys the commit that was live. The settings production needs are in the repository's
`docs/deployment.md`, and the rest in `docs/development.md`.

## 3. What changes, and for whom

Summarise the release for the maintainer, in three groups, each change with its PR:

- **Callers of `/authenticate`:** new or changed status codes, error codes, messages,
  headers such as `Retry-After`, fields and validation. Compare
  `git diff origin/main origin/dev -- README.md app/docs/ app/models/`. Add `openapi.json` once a
  release has put it on `main` (it came with 5.34.0): its diff shows every change to the schema.
- **Operators:** `/metrics` (new families, labels, or a changed shape in the JSON view), settings,
  log lines, `/health`.
- **No one outside:** tests, CI, docs and the agent material.

Say which changes need something done before the release (a setting), and which callers should hear
about. The GitHub Release's notes are generated from the PR titles by the workflow; this summary is
for the maintainer's decision and any announcement.

## 4. After the release

When the maintainer says the run has finished:

```bash
gh run list --repo pesu-dev/auth --workflow deploy_prod.yml --limit 1     # success, or which job failed
curl -s https://pesuauth.onrender.com/health                              # the new version, environment "production"
gh release view vX.Y.Z --repo pesu-dev/auth --json tagName,isDraft,publishedAt
git fetch origin && git log --oneline -1 origin/main                      # moved to the released commit
curl -s -o /dev/null -w "%{http_code}\n" https://hub.docker.com/v2/repositories/pesudev/pesu-auth/tags/vX.Y.Z
curl -s -w "\n%{http_code}\n" -X POST https://pesuauth.onrender.com/authenticate \
  -H "Content-Type: application/json" -d '{}'                             # 400, without calling PESU
```

The `curl` smoke tests in `run-locally` work against either host in place of `localhost:5000`,
except `/metrics`: both hosted services set `METRICS_TOKEN`, so read it only with a token the human
gave you, and never print it (`diagnose-production`).

A run that failed before the deploy (its checks, the approval, the image) left production as it
was. If the deploy itself failed, the workflow has already redeployed the commit that was live
before, and `/health` still shows the old version. If a job after the deploy failed, the new commit
is live without its release or `main` update; the maintainer fixes the cause and re-runs the failed
jobs. Anything wrong in production itself is `diagnose-production`.

## Never

Start Deploy to Production or Deploy to Staging, approve `promote-gate`, call Render, create, edit
or delete a release or a tag, or push to `main` or `dev`.
