---
name: open-pull-request
description: Turn a finished pesu-auth branch into a pull request - Conventional Commits with explanatory bodies, rebase on origin/dev, final checks, push the branch to pesu-dev/auth, and gh pr create to dev with the PR template filled in truthfully. Use as the last step of any change. Never merges.
---

# Opening a pull request

Policy: the PR comes **from a branch of `pesu-dev/auth` itself**, not a fork
(`.github/CONTRIBUTING.md`), that branch is **not `dev` or `main`**, and the PR targets **`dev`**.
CI's *PR source checker* enforces all three.

## 1. Preconditions

- Definition of done in `.agents/pesudev-skills/auth/docs/autonomous-workflow.md` is met.
- Version bumped once (`bump-version`).
- The PR will close an issue its author is assigned to
  (`gh issue view <n> --repo pesu-dev/auth --json assignees`), unless the author is a maintainer
  (`gh api repos/pesu-dev/auth/collaborators/<login>/permission --jq .role_name` prints `admin` or
  `maintain`). The *Assigned to issue* check fails it otherwise.
- `git status` is clean; `.env`, benchmark results and scratch files are not staged (`.gitignore`
  covers `.env`, `*.csv`, `*.png`).

## 2. Commits

Conventional Commits, matching `git log` in the repo:

```
<type>[!]: <what changed, imperative, lowercase, no period>

<Why the change was needed: the problem, who it affects.>

<How it works and why this approach, including alternatives rejected and library behaviour relied
on. Mention anything a reviewer would otherwise have to rediscover.>

<Verification: tests added, counts, coverage, live tests run or not.>
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`; `!` after the type (and a
`BREAKING CHANGE:` paragraph) for incompatible changes. Keep the version bump in its own
`chore: bump version to X.Y.Z` commit. Wrap bodies at about 100 columns. Add any attribution
trailers your tool or the human requires.

Tidy history before pushing if it contains fixup noise:
`git rebase -i` is interactive; instead use `git reset --soft origin/dev` and recommit in logical
units, or leave the history as is (PRs are squash-merged).

## 3. Rebase and final checks

```bash
git fetch origin
git rebase origin/dev
uv sync --all-groups
uv run pre-commit run --all-files --hook-stage manual     # manual: with the two hooks only CI runs
```

If `openapi.json` conflicts, do not merge the JSON by hand. Resolve the other files, run
`uv run python scripts/export_openapi.py`, which replaces the whole file, then
`git add openapi.json` and `git rebase --continue`.

Re-check the version against the new base (`bump-version`) if `dev` moved.

## 4. Push the branch

```bash
git remote -v                                # origin must be pesu-dev/auth
git branch --show-current                    # never dev or main
git push -u origin HEAD
```

For every later push, do not rebase on `origin/dev` as in section 3. Start with `git pull --rebase`,
since CI can have committed to the branch ("What CI commits to your branch" in
`.agents/pesudev-skills/auth/docs/ci-cd.md`), run the checks and push. Only if the branch conflicts
with `dev`, rebase it on `origin/dev` after that pull, and push with `git push --force-with-lease`.
A pull after the rebase would put `dev`'s commits into your pull request.

If `origin` is a fork, the clone predates the move away from forks: load `setup-environment`,
which re-points the remotes, then push. Push only to a branch you created; if the push is rejected
because the branch already exists on `origin`, pick another name rather than forcing it.

## 5. Create the PR

Title: the Conventional Commit line of the change (e.g. `feat: add apiVersion to /health`). Use
`feat!:`/`fix!:` for a breaking change, and link the issue in the body, as the template's comment
says.

Body: `.github/PULL_REQUEST_TEMPLATE.md`, filled in truthfully:

- **Description:** purpose, problem, context; `Fixes: #<n>` (or `Closes #<n>`) for each issue it
  closes, which GitHub links to the PR, and `Related: #<n>`; delete the HTML comment.
- **Type of Change:** tick only what applies (breaking changes must be ticked and explained).
- **How Has This Been Tested?:** tick the suites you actually ran; test configuration (OS,
  `Python 3.14 via uv`, Docker build tested or not). State plainly if live tests were not run.
- **Checklist:** tick only items actually done; leave others unticked.
- **Affected API Behaviour:** tick the files touched.
- **Screenshots / API Demos:** real `curl` output for behaviour changes (redact credentials and
  personal data). Mandatory for breaking changes.
- **Additional Notes:** limitations, follow-ups, anything not verified.

```bash
gh pr create --repo pesu-dev/auth --base dev \
  --head <branch> \
  --title "feat: ..." --body-file /path/outside/repo/pr-body.md
```

End the body with any attribution line your tool or the human requires.

## 6. After opening

Report the PR URL. If the work turned up something it does not fix, write it up as an issue with
`open-issue` (only when the human asks) and link it from the PR. Watch the checks
(`gh pr checks <n> --repo pesu-dev/auth --watch`) and load `fix-ci` for any failure. CI runs the
live tests on the PR; say in the PR whether they passed. For comments, load `address-review`. Do not
merge, request merges, or ping maintainers repeatedly.

Once a maintainer merges it, CI Checks run on `dev` and then Deploy to Staging. If you are still
working with the human, check that staging took it:

```bash
gh run list --repo pesu-dev/auth --workflow deploy_staging.yml --limit 1      # success, on the merge commit
curl -s https://pesuauth-dev.onrender.com/health                              # the PR's version or later, "staging"
```

A later version means another PR merged after it, and its deploy carried this one. A failed run is
`fix-ci`. If the change left the agent material stale, `update-agent-skills` is next.
