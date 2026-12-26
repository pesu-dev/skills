---
name: open-pull-request
description: Turn a finished ask-pesu branch into a pull request - Conventional Commits with explanatory bodies, rebase on origin/dev, final checks, push the branch to pesu-dev/ask-pesu, and gh pr create to dev with the template filled in truthfully. Use as the last step of any change. Never merges.
---

# Opening a pull request

The PR comes **from a branch of `pesu-dev/ask-pesu`**, not a fork. That branch is **not `dev` or
`main`**, and the PR targets **`dev`**. `validate-pr-origin` fails anything else, whatever an old
issue or comment says about forks.

## 1. Before

- The definition of done in `.agents/pesudev-skills/ask-pesu/docs/autonomous-workflow.md` is met.
- `git status --short` is clean, and `git diff origin/dev...HEAD --stat` lists only what you meant
  to change: no `.env`, dumps, notebook outputs, scratch scripts, vendored copies or file-mode
  changes.

## 2. Commits

```
<type>[(scope)]: <what is different, imperative, lowercase, no full stop>

<Why: the problem, and who it affected.>

<How it works, what was rejected, what was measured. This is the place for the reasoning and the
numbers that do not belong in comments.>
```

Types: `feat`, `fix`, `docs`, `refactor`, `ci`, `chore`, with `!` for a breaking change. Add the
attribution trailers your tool or the human requires. There is no version to bump.

## 3. Rebase and check

```bash
git fetch origin && git rebase origin/dev
uv sync --extra api --extra db
uv run pre-commit run --all-files && uv run python scripts/check_duplication.py
```

A conflict in `uv.lock` or `requirements.txt`: take `dev`'s version, then make the change again with
the commands in `update-dependencies`. Never merge them by hand.

## 4. Push

```bash
git remote -v                    # origin is pesu-dev/ask-pesu; a fork: setup-environment
git branch --show-current        # not dev or main
git push -u origin HEAD
```

A 403 means that the human has no write access yet: `.github/CONTRIBUTING.md` says how to ask for
it. If the branch exists on `origin` already and is not yours, choose another name.

## 5. Create it

The title is the squash commit on `dev`: a Conventional Commit line for the whole change.

Fill in `.github/PULL_REQUEST_TEMPLATE.md`, and delete its first comment:

- **Description:** what and why, and `Fixes: #<n>` for the issue it closes.
- **How Has This Been Tested?:** tick only what you ran. Under it, add the commands with their
  results, and a "Not run" list with reasons.
- **Type of Change, Checklist and Affected Areas:** tick only what is true.
- **Evidence:** the `curl` output, before and after answers, or screenshots taken with `ENV=test`.
- **Additional Notes:** for `services/db`, "First runs in production", and what to watch. New
  variables, and the Spaces that need them **before the merge**. Whether a backfill is needed. What
  goes stale in the agent material.

```bash
gh pr create --repo pesu-dev/ask-pesu --base dev --head <branch> \
  --title "fix: ..." --body-file <file outside the repository>
```

## 6. After

Report the URL, then watch: `gh pr checks <n> --repo pesu-dev/ask-pesu --watch`. For a red check,
`fix-ci`. For comments, `address-review`. Do not merge, and do not chase reviewers. CODEOWNERS
decides who reviews.

Once it is merged, `askpesu-dev` gets the api and Docker Container Build builds both images. If you
are still working with the human, check both:

```bash
gh run list --repo pesu-dev/ask-pesu --branch dev --limit 6
```
