# CI/CD and branching

## Branches

- `pesu-dev/oauth2` has one long-lived branch, **`main`**: the default, and what staging runs. There
  is no `dev`.
- Contributors clone `pesu-dev/oauth2` and push their branches to it. Forks are not accepted. Check
  with `git remote -v`; `.github/CONTRIBUTING.md` says how to repoint a clone of a fork.
- Name a branch `(github-username)/feature-description`, from an up-to-date `origin/main`. The
  username is that of the person you work for. Everyone shares the namespace: check that
  `git ls-remote --heads origin <name>` prints nothing, and push only to your own branches.
- A maintainer merges through a merge queue, which runs the required check,
  `Greenlight - CI checks`, again on `main` with the PR applied. A code owner has to approve, and
  every review thread has to be resolved.
- PRs are squash-merged. The commit on `main` takes the PR's title, or, if the PR has a single
  commit, that commit's title, so make both right.
- CI runs only on a pull request to `main`. One stacked on another branch gets no checks until its
  base becomes `main`.

## Checks on a pull request

All are jobs of `ci_checks.yml`. `Greenlight - CI checks` passes when none of them failed.

| Check                             | What it does                                                             | Reproduce locally                                                                                            |
| --------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| `PR source checker`               | Not a fork, and not from `main`                                          | `gh pr view <n> --repo pesu-dev/oauth2 --json isCrossRepository,headRefName,baseRefName`                     |
| `Package checks & Typecheck`      | Version raised, `.github/agents/` in step with the roles, types and lint | `node scripts/check_version_bump.mjs`, `node scripts/sync_agents.mjs --check`, `pnpm typecheck`, `pnpm lint` |
| `Unit tests`                      | Unit tests, with 95% coverage                                            | `pnpm test:coverage`                                                                                         |
| `Integration tests`               | Flows against `mongo:7` in a container                                   | `pnpm test:integration`                                                                                      |
| `Next.js Production Build`        | The build, without any secret set                                        | `pnpm build`                                                                                                 |
| `Build image on PR / Build image` | Builds the Docker image and pushes nothing                               | `docker build -t pesu-oauth2 .`                                                                              |

**The version**: every pull request raises `version` in `package.json` above the one on `main`. When
another PR merges first with your number, raise yours again. Only a change to nothing but `.agents/`
and `.github/agents/` needs no new version, because none of it is deployed.

## After the merge

1. CI runs again on `main`. When it passes, **Staging Deploy** builds the image, tags it with the
   commit, deploys it to `https://pesu-oauth2-staging.onrender.com` and tags it `staging`. This
   happens for every merge, whatever it changed.
1. **Promote Staging to Production** (`prod_deploy.yml`) is started by hand from `main`. A
   maintainer approves it at the `promote-gate` environment. It deploys the image that staging
   runs, tags the commit `v<version>`, and publishes a GitHub release. If the deploy fails, it puts
   the previous image back and stops.
1. It stops with an error when the tag `v<version>` already exists on another commit. That happens
   when nothing but the agent material changed since the last release: there is nothing to release.

`prepare-release` has the maintainer's checklist.

## Skills updates

`.agents/pesudev-skills` follows pesu-dev/skills' `main`:

1. **Update agent skills** (`update_skills.yml`) opens a pull request from
   `chore/bump-agent-skills` minutes after a merge there changes `common/` or `oauth2/`.
   pesu-dev/skills starts it; a maintainer can too, with
   `gh workflow run update_skills.yml --repo pesu-dev/oauth2 --ref main`. A newer commit replaces
   whatever is on that branch, so never push there. A change to another project's folder opens
   nothing.
1. **It merges itself** once the checks pass, as the release app `pesu-dev-gh-app[bot]`.
   `.github/scripts/check_skills_merge.mjs` decides: only the app's own pull request, not a draft,
   with one commit that is exactly the generated change, and with every required check green. If it
   stays open, the latest run says why. To hold one, a maintainer converts it to a draft.
1. **Once a day** pesu-dev/skills starts the workflow again, in case a run was missed or failed. It
   does whichever of the two is due, so it also opens a pull request that was closed again.

To undo an update, revert the change in pesu-dev/skills. A revert here lasts a day at most.

## Never

- Push to `main` or to a branch you did not create. Delete branches, or merge or approve PRs.
- Start a deploy or a promotion, approve one, or run GHCR Cleanup.
- Edit secrets, variables, environments, rulesets, or anything on Render or Atlas.
- Weaken or skip a check to get a pull request green.

## Reading results

```bash
gh pr checks <n> --repo pesu-dev/oauth2
gh run list --repo pesu-dev/oauth2 --branch <branch> --limit 5
gh run view <run-id> --repo pesu-dev/oauth2 --log-failed
```
