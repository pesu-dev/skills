---
name: open-pull-request
description: Turn a finished PESU OAuth2 branch into a pull request - Conventional Commits with explanatory bodies, rebase on origin/main, version, final checks, push the branch to pesu-dev/oauth2, and gh pr create to main with the template filled in truthfully. Use as the last step of any change. Never merges.
---

# Opening a pull request

The PR comes **from a branch of `pesu-dev/oauth2`**, not a fork, and targets **`main`**.
`PR source checker` fails anything else.

## 1. Before

- The definition of done in `.agents/pesudev-skills/oauth2/docs/autonomous-workflow.md` is met.
- It is one piece of functionality. If it is two, open two, the second after the first has merged:
  CI does not run on a pull request to another branch. If the second cannot wait, see section 7.
- `git status --short` is clean, and `git diff origin/main...HEAD --stat` lists only what you meant
  to change: no `.env`, `scratch/`, screenshots, notes or reformatted files.

## 2. Commits

```
<type>: <what is different, imperative, lowercase, no full stop>

<Why: the problem, and who it affected.>

<How it works, what was rejected, which section of a standard applies.>
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `perf`, `ci`, `build`, `revert`.
Stage files by name. Add the attribution trailers your tool or the human requires.

## 3. Rebase, version, check

```bash
git fetch origin && git rebase origin/main
```

Then `bump-version`, and `run-checks`. A conflict in `package.json`'s version: take the higher one
and raise it again. In `pnpm-lock.yaml`: take `main`'s, then `pnpm install`.

## 4. Push

```bash
git remote -v                    # origin is pesu-dev/oauth2; a fork: setup-environment
git branch --show-current        # <username>/<slug>, not main
git push -u origin HEAD
```

A 403 means that the human has no write access yet: `.github/CONTRIBUTING.md` says how to ask for
it. If the branch exists on `origin` already and is not yours, choose another name.

## 5. Create it

The title is the squash commit on `main`, and becomes a line in the release notes: a Conventional
Commit line for the whole change.

Fill in `.github/PULL_REQUEST_TEMPLATE.md`:

- **Description:** what and why, and `Closes #<n>`. For apps: what they would notice, or "nothing".
- **Type of change, Testing, Checklist:** tick only what is true and what you ran. Under Testing,
  add the results, the mistakes you made on purpose with the tests that caught them, and a "Not run"
  list with reasons.
- **Notes:** what a maintainer has to do **before the merge**, first: a variable on Render, an
  index, a query to check the data. Then screenshots with invented data, follow-ups, and what goes
  stale in the agent material.

```bash
gh pr create --repo pesu-dev/oauth2 --base main --head <branch> \
  --title "fix: ..." --body-file <file outside the repository>
```

Read it once more as a stranger: nothing private, no hint of a vulnerability, no real person's data.

## 6. After

Report the URL, then watch: `gh pr checks <n> --repo pesu-dev/oauth2 --watch`. For a red check,
`fix-ci`. For comments, `address-review`. Do not merge, and do not chase reviewers.
`.github/CODEOWNERS` decides who reviews.

If `main` moves and takes your version, raise it again and push.

## 7. One that builds on another

Open it with the first one's branch as `--base`, and say at the top of both which comes first. It
gets no CI until its base is `main`, so say what you ran. A change to the first one goes on its
branch, and the second is rebased on it.

When the first has been squash-merged, its commits are not on `main`, only their sum is. A plain
rebase meets them again as conflicts, so leave them behind:

```bash
git fetch origin
git rebase --onto origin/main <last commit of the first branch> <second branch>
gh pr edit <n> --repo pesu-dev/oauth2 --base main
git push --force-with-lease                      # your own branch; this starts CI
```

Raise the version again, and check that `git diff origin/main...HEAD --stat` lists only the second
change.
