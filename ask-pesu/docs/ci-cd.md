# CI/CD and branching for agents

`docs/ci-cd.md` in the repository describes every workflow, the Spaces, releases and rollback. This
file adds what an agent needs to work within them.

## Branches

- `pesu-dev/ask-pesu` has two long-lived branches: **`dev`** (the default, deployed to
  `askpesu-dev`) and **`main`** (production; only Deploy to Production moves it, by fast-forward).
- Contributors clone `pesu-dev/ask-pesu` and push their branches to it. Forks are not accepted.
  Check with `git remote -v`; `docs/development.md` says how to repoint a clone of a fork.
- Name a branch for its change (`feat/...`, `fix/...`, `docs/...`), and create it from an up-to-date
  `origin/dev`. Everyone shares the namespace: check that `git ls-remote --heads origin <name>`
  prints nothing, and push only to your own branches.
- A maintainer merges through a merge queue, which runs the three required checks
  (`validate-pr-origin`, `pre-commit-checks` and `contract`) again on `dev` with the PR applied.
- PRs are squash-merged. The commit on `dev` takes the PR's title, or, if the PR has a single
  commit, that commit's title, so make both right.
- `dev` ahead of `main` is the normal state. Do not report it as a problem.

## Checks on a pull request

| Check                | Workflow          | What it does                                                                                        | Reproduce locally                                                                          |
| -------------------- | ----------------- | --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `validate-pr-origin` | `source.yaml`     | Not a fork, head not `dev` or `main`, base `dev`                                                    | `gh pr view <n> --repo pesu-dev/ask-pesu --json isCrossRepository,headRefName,baseRefName` |
| `pre-commit-checks`  | `pre-commit.yaml` | Every hook, with the `.agents/pesudev-skills` submodule checked out                                 | `uv run pre-commit run --all-files`                                                        |
| `contract`           | `contract.yaml`   | Shared files tracked once, `requirements.txt` in step, `scripts/check_duplication.py`, deploy trees | `uv run python scripts/check_duplication.py`, and the recompile in `update-dependencies`   |
| `frontend`           | `frontend.yaml`   | Typecheck and vitest, only when `services/api/frontend/` or the workflow changes                    | `npm ci && npm run typecheck && npm test` in `services/api/frontend`                       |

No check builds an image on a pull request, runs the Python code or runs the frontend's lint or
build. `docker.yaml` builds both images after the merge, so a broken Dockerfile or dependency shows
up on `dev`: build them yourself first.

## After the merge

- **Deploy API to Dev** ships the api to `askpesu-dev`, whatever the change was.
- **Docker Container Build** builds both images and starts them against `ask-pesu-dev`. Its db
  container is a real listener.
- **Deploy to Production** is started by a maintainer listed in `PROD_DEPLOYMENT_ALLOWED_USERS`. It
  deploys both services, and it is the only thing that deploys `services/db`.

## Skills updates

`.agents/pesudev-skills` follows pesu-dev/skills' `main`:

1. **Update agent skills** (`update_skills.yaml`) opens a pull request from
   `chore/bump-agent-skills` minutes after a merge there changes `common/` or `ask-pesu/`.
   pesu-dev/skills starts it; a maintainer can too, with
   `gh workflow run update_skills.yaml --repo pesu-dev/ask-pesu --ref dev`. A newer commit replaces
   whatever is on that branch, so never push there. A change to another project's folder opens
   nothing.
1. **It merges itself** once the checks pass, as the release app `pesu-dev-gh-app[bot]`.
   `.github/scripts/check_skills_merge.py` decides: only the app's own pull request, not a draft,
   with one commit that is exactly the generated change, and with every required check green. If it
   stays open, the latest run says why. To hold one, a maintainer converts it to a draft.
1. **Once a day** pesu-dev/skills starts the workflow again, in case a run was missed or failed. It
   does whichever of the two is due, so it also opens a pull request that was closed again.

To undo an update, revert the change in pesu-dev/skills. A revert here lasts a day at most.

## Never

- Push to `dev` or `main`, or to a branch you did not create. Delete branches, or merge or approve
  PRs.
- Start any deploy, run `docker.yaml` by hand, or push to a Hugging Face Space.
- Edit secrets, variables, rulesets or Space settings.
- Weaken or skip a check to get a pull request green.

## Reading results

```bash
gh pr checks <n> --repo pesu-dev/ask-pesu
gh run list --repo pesu-dev/ask-pesu --branch <branch> --limit 5
gh run view <run-id> --repo pesu-dev/ask-pesu --log-failed
```
