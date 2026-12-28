# CI/CD and branching

How changes reach `dev`, what CI checks, and how releases happen. The repository's
`docs/deployment.md` describes the environments and the release steps for humans; this file is what
an agent needs to work within them.

## Branches and remotes

- `pesu-dev/auth` has two long-lived branches: **`dev`** (integration, deployed to staging) and
  **`main`** (production, only ever fast-forwarded to a released commit by the production workflow).
  The default branch is `dev`.
- Contributors clone `pesu-dev/auth` itself and push their branches to it
  (`.github/CONTRIBUTING.md`); forks are not accepted. `origin` is
  `https://github.com/pesu-dev/auth` (check with `git remote -v`). A clone from the old fork
  workflow has the fork as `origin` and pesu-dev/auth as `upstream`; fix it with
  `git remote rename origin fork && git remote rename upstream origin && git fetch origin && git branch -u origin/dev dev`
  (with no `upstream` remote, run `git remote add origin https://github.com/pesu-dev/auth.git`
  instead of the second rename).
- Feature branches are named for the change (`feat/metrics-bearer-token`, `fix/...`, `docs/...`),
  created from an up-to-date `origin/dev`. Everyone shares the branch namespace: pick a name nobody
  uses (`git ls-remote --heads origin <name>` prints nothing), and push only to your own branches.
- Nobody pushes to `dev` or `main` directly; changes land by PR into `dev`, squash-merged with a
  Conventional Commit title and `(#<PR number>)`.

## Workflows (`.github/workflows/`)

**CI Checks** (`ci_checks.yml`) runs on every PR, on pushes to `dev` and in the merge queue. Its jobs:

| Job                             | What it checks                                                                                                                                                                                                                                                                                                                                                                                            | Reproduce locally                                                                                                                                                         |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PR source checker               | The PR comes from a branch of `pesu-dev/auth` (not a fork), its head branch is not `dev` or `main`, and its base is `dev`. Every other job waits for it                                                                                                                                                                                                                                                   | `gh pr view <n> --repo pesu-dev/auth --json isCrossRepository,headRefName,baseRefName`                                                                                    |
| Generate files                  | PRs only, not Dependabot's or Update agent skills': works out whether the branch still has a version of its own, and regenerates `uv.lock` and `openapi.json`. It runs the PR's code, so it has no secrets. See "What CI commits to your branch"                                                                                                                                                          | `uv lock`, and `uv run python scripts/export_openapi.py`                                                                                                                  |
| Update the pull request         | Commits those files, or merges `dev`, as the release app. If it pushed, the rest of this run is skipped, Greenlight too, and the new commit gets a run of its own. Every job below waits for it                                                                                                                                                                                                           | none                                                                                                                                                                      |
| Pre-commit hooks                | Checkout with the `.agents/pesudev-skills` submodule, `uv sync --locked`, then every hook in `.pre-commit-config.yaml` except `pytest` (`SKIP=pytest`), those that only CI runs included (`--hook-stage manual`): file hygiene, `mdformat`, ruff, mypy, `uv-lock`, `sync-agents`, `export-openapi`, test naming, debug statements                                                                         | `SKIP=pytest uv run pre-commit run --all-files --hook-stage manual`; mypy alone: `uv run --all-groups mypy`                                                               |
| Test suite & coverage           | `uv sync --locked --all-groups`, then `uv run python scripts/run_tests.py` with the 100% line and branch gate. The `TEST_*` secrets reach it on PRs, in the merge queue and on pushes to `dev`, so it runs the live tests there. Dependabot's PRs get no secrets and run the reduced suite, saying so in the run summary                                                                                  | `uv run python scripts/run_tests.py`                                                                                                                                      |
| Build image on PR               | PRs only: the image builds for the PR's head commit (`pesu-dev/actions` `build_push_image.yml`, `push: false`)                                                                                                                                                                                                                                                                                            | `docker build . --tag pesu-auth-test`                                                                                                                                     |
| Container security & smoke test | The image runs as UID 10001, answers `/health` within 60 seconds of starting (polled every second), then Docker reports its `HEALTHCHECK` `healthy` within another 60 seconds. On failure it prints the container logs                                                                                                                                                                                    | the Docker steps in the `run-locally` skill                                                                                                                               |
| Version check                   | `.github/scripts/check_version_bump.py`: `project.version` is exactly one step above the base's, and `uv.lock` records the same version. A PR by Dependabot or Update agent skills changing only `.agents/` and `.github/` needs no bump. The job finds the PR's author and changed files every time (on the PR, in the merge queue and on the push to `dev`), so the exemption holds after the merge too | `python3 .github/scripts/check_version_bump.py --base-pyproject <(git show origin/dev:pyproject.toml) --head-pyproject pyproject.toml --head-lock uv.lock --base-ref dev` |
| Greenlight - CI checks          | Fails if a job above failed, was cancelled or was skipped. Two exceptions: the image build may be skipped outside a PR, and Generate files is not looked at, because the other checks say what is out of date                                                                                                                                                                                             | none                                                                                                                                                                      |

The other workflows:

| Workflow                                            | Trigger                                                                   | What it does                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| --------------------------------------------------- | ------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Assignment Check (`assignment_check.yml`)           | PRs opened, edited, reopened or pushed to; the merge queue                | Job *Assigned to issue*: asks GitHub which issues the PR closes (`Closes #N`, `Fixes #N` or `Resolves #N` in its description, or a link under Development in its sidebar) and fails if there are none or the PR's author is not assigned to each. Maintainers (`admin` and `maintain` roles) and bots, Dependabot and Copilot's cloud agent included, are exempt, and merge-queue runs pass at once. A workflow of its own, so editing a description re-runs only this. Required, with *Greenlight - CI checks*, by the `repo rules` ruleset on `dev` and `main` |
| Copilot Setup Steps (`copilot-setup-steps.yml`)     | pushes and PRs that change it, manual dispatch                            | The environment GitHub Copilot's cloud agent starts in: checkout with the submodule, Python 3.14, `astral-sh/setup-uv`, `uv sync --locked --all-groups`, `contents: read`. No `TEST_*` secrets                                                                                                                                                                                                                                                                                                                                                                   |
| Update agent skills (`update_skills.yml`)           | pesu-dev/skills' event; CI passing on its PR; manual on `dev`             | Moves the submodule to the last commit on pesu-dev/skills' `main` that changed `common/` or `auth/`, regenerates `.github/agents/`, and opens a pull request from `chore/bump-agent-skills`, or updates the open one. Once CI Checks pass on it, runs again and merges it. pesu-dev/skills sends the event when a merge there changes `common/` or `auth/`, and once a day. See "Submodule bumps"                                                                                                                                                                |
| Deploy to Staging (`deploy_staging.yml`)            | after CI Checks succeeds on a push to `dev`, or manual on `dev`           | Skips if `dev` moved past the validated commit; otherwise deploys that commit to Render staging (`pesu-dev/actions` `deploy_render.yml`) and waits for it to go live                                                                                                                                                                                                                                                                                                                                                                                             |
| Refresh pull requests (`refresh_pull_requests.yml`) | a push to `dev` that changes `pyproject.toml`, as nearly every merge does | Merges `dev` into each open PR that has the version this merge took, whose CI then raises it again. One that conflicts is left to its author                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Deploy to Production (`deploy_prod.yml`)            | manual, on `dev` only                                                     | Checks, approval in the `promote-gate` environment, deploy with automatic rollback, release, then `main` fast-forwarded. See "Deployment flow"                                                                                                                                                                                                                                                                                                                                                                                                                   |

## What CI commits to your branch

Raise the version, run `uv lock` and regenerate `openapi.json` yourself, as part of the change. CI
is the safety net for whoever forgets. On a pull request it commits, as `pesu-dev-gh-app[bot]`:

- the next **minor** version, if the branch still has the version it started from, or another pull
  request has been merged with the same one. Any other version is kept, so a patch or a major is
  yours to set;
- `uv.lock` and `openapi.json`, if they are out of date.

When it has to raise the version and `dev` has a new one by then, it merges `dev` into the branch
first. Refresh pull requests does that too, as soon as a merge takes the version yours has. So
`git pull --rebase` before you push again.

When the branch conflicts with `dev`, all of this is yours to do. GitHub starts no CI for a pull
request with a conflict, so its checks stay missing instead of failing. In this order:

```bash
git pull --rebase                 # first what CI committed to the branch
git rebase origin/dev             # resolve the conflict, then check the version (bump-version)
git push --force-with-lease       # no git pull --rebase in between: it brings the conflict back
```

The *Version check*, `uv-lock` and `export-openapi` still run afterwards, and fail if something is
still out of date. The two hooks run only in CI: a commit and a plain `pre-commit run` skip them,
and `--hook-stage manual` runs them too.

## Submodule bumps

A pesu-dev/skills change to `common/` or `auth/` reaches `dev` through a pull request here. A change
to another project's folder opens none: the next update brings it along. Two things can open it:

1. **Update agent skills**, within minutes of the merge there. pesu-dev/skills' Notify auth workflow
   starts it, and a maintainer can too:
   `gh workflow run update_skills.yml --repo pesu-dev/auth --ref dev`. Its Daily update check starts
   it once a day as well, in case a run was missed or failed: that opens, updates or merges the pull
   request, whichever is due. There is one such pull request at a time: a newer commit updates it,
   replacing whatever was pushed to its branch, so never push there. Its author is the release app,
   `pesu-dev-gh-app[bot]`, and it merges itself (below).
1. **Anyone, by hand**, if the workflow fails: `update-agent-skills`, section 6.

The workflow's needs no version bump: it changes only `.agents/` and `.github/`, which no image is
built from, and the Version check exempts the app when it touches nothing else, on the PR, in the
merge queue and on the push to `dev`. *Assigned to issue* exempts it as a bot. A pull request opened
by hand bumps the version like any other.

If the bump adds or removes a role or changes a role's frontmatter, `.github/agents/` has to be
regenerated or `sync-agents` fails. Update agent skills does it. A bump that only changes role
bodies, skills or docs passes as is.

Update agent skills runs again when CI Checks pass on the pull request it opened, and merges it as
the release app, whose place on the ruleset's bypass list skips the approval and the merge queue.
The review was the one in pesu-dev/skills, where a code owner has to approve. The bypass would skip
the required checks too, so `.github/scripts/check_skills_merge.py` reads them first. It lets
through only the app's own pull request, not a draft, with one commit that is exactly the change the
workflow would make and that passed every check the ruleset requires. Otherwise the pull request
stays open.

- **CI failed:** re-running it until it passes merges the pull request.
- **CI passed, but it is still open:** the latest Update agent skills run says why. A maintainer
  starts the workflow again to retry, or merges it like any other pull request.
- **To hold one:** a maintainer converts it to a draft and, once it is ready again, starts the
  workflow. Closing it does not hold it: the daily check opens it again.
- **To undo one that merged:** revert the change in pesu-dev/skills. A revert here lasts a day at
  most, until the daily check.

## Deployment flow

1. PR opened or updated → CI Checks on the PR (with the live tests), and Render builds a preview of
   it at `https://pesuauth-dev-pr-<n>.onrender.com`. A preview runs the PR's unreviewed code with
   pesuauth-dev's environment variables, so its `/health` reports `staging`; it is not staging, and
   it is removed when the PR closes. Because it starts as `staging`, a variable the PR's code
   requires there (as `PESU_AUTH_TRUSTED_PROXIES` is) must be set on pesuauth-dev before the preview
   builds, or the preview fails to start.
1. PR merged into `dev` (through the merge queue, which runs CI Checks with the live tests again;
   Update agent skills merges without it) → CI Checks on `dev` → Deploy to Staging
   (`https://pesuauth-dev.onrender.com`). Render builds the commit itself; staging publishes no
   image.
1. A maintainer validates staging, then starts Deploy to Production on `dev`. It releases `dev`'s
   latest commit:
   1. **Checks:** CI Checks passed on that commit's push to `dev`, the version is newer than the
      latest `v*` tag, and the Docker Hub credentials are set.
   1. **Approval:** a reviewer of the `promote-gate` environment approves.
   1. **Deploy:** the commit live on production is recorded, the image is built for `linux/amd64`
      and `linux/arm64` and pushed to GHCR as `:<sha>`, and Render production deploys the commit. If
      that fails, the recorded commit is redeployed and the run is marked failed.
   1. **Release:** the image is tagged `vX.Y.Z`, `latest` and `prod` on GHCR
      (`ghcr.io/pesu-dev/pesu-auth`) and Docker Hub (`pesudev/pesu-auth`), and the git tag and
      GitHub Release are created.
   1. **Update `main`:** `main` is fast-forwarded to the released commit.
1. `/health` shows the deployed `version` and its `environment` (`production` or `staging`), and
   `/openapi.json` shows the version as `info.version`.

The app refuses to start in `production` without `PESU_AUTH_TRUSTED_PROXIES`, so a release whose
code needs a variable pesuauth does not have yet fails at the deploy and is rolled back: the
maintainer sets it on pesuauth before starting Deploy to Production.

A run that fails after the deploy has already put the new commit on production; a maintainer fixes
the cause and re-runs the failed jobs. Agents perform none of this.

## Things agents must never do

- Push to `dev` or `main`, or to a branch they did not create; delete branches; merge PRs; approve
  PRs.
- Start Deploy to Staging or Deploy to Production, approve `promote-gate`, or call Render.
- Edit secrets, repository variables or environment settings.
- Change workflows to skip or weaken a check to get a PR green.

## Reading CI results

```bash
gh pr checks <pr-number> --repo pesu-dev/auth
gh run list --repo pesu-dev/auth --branch <branch> --limit 5
gh run view <run-id> --repo pesu-dev/auth --log-failed
```

See the `fix-ci` skill for failure-by-failure diagnosis.
