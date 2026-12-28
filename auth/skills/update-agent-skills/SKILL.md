---
name: update-agent-skills
description: Keep pesu-auth's agent material in step with the code - find what a merged change made stale in AGENTS.md, the skills, the roles and the reference docs, fix it with a pull request to pesu-dev/skills, try it inside pesu-auth with the submodule at that branch, then bump the submodule here. Use after a merged pesu-auth change that the material describes, when the material is wrong, or to bring a merged pesu-dev/skills change into pesu-auth when no pull request opened for it.
---

# Updating the agent skills

`AGENTS.md`, the skills, the roles and the reference docs live in pesu-dev/skills and reach this
repository through the `.agents/pesudev-skills` submodule, pinned to one commit. A pesu-auth change
they describe leaves them stale until two more pull requests merge: one in pesu-dev/skills that
fixes the text, then one here that moves the submodule to it. Never edit `AGENTS.md`, `.agents/` or
`.github/agents/` in this repository to get there.

| Situation                                                                        | Do                                                                    |
| -------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| An open pesu-auth PR changes something the material names or describes           | Say so in the PR's Additional Notes; fix the material once it merges  |
| The material is wrong about `dev` today                                          | Sections 1 to 6                                                       |
| A pesu-dev/skills PR merged, and pesu-auth should have it                        | Section 6                                                             |
| Working autonomously (`.agents/pesudev-skills/auth/docs/autonomous-workflow.md`) | List what is stale under Open items; open these PRs when a human asks |

The material describes pesu-auth's `dev` branch, and pesu-dev/skills' CI checks it against `dev`, so
write it after the change it describes has merged, not alongside.

## 1. Find what is stale

```bash
gh pr diff <n> --repo pesu-dev/auth                                    # what the merged change did
git -C .agents/pesudev-skills fetch origin main                       # the material as it is now
git -C .agents/pesudev-skills grep -n "<old name>" FETCH_HEAD -- auth common README.md
```

The submodule may be pinned behind pesu-dev/skills' `main`, so search `main` itself: `git grep`
reads the fetched commit without checking it out, and pesu-auth's working tree does not change.

Search for every name the change renamed, removed or redefined: files, functions, classes, tests,
settings and flags, metric families and their labels, error classes and messages, status codes. Then
search for what it changed without a name: counts ("both 503s", "29 skills"), orders of checks,
defaults, and sentences that describe the old behaviour. A JSON field has two spellings
(`upstreamCircuitState`, `upstream_circuit_state`), and plurals and code blocks count too. Check the
roles' bodies, the tables in `AGENTS.md`, and the rows of
`.agents/pesudev-skills/auth/docs/known-issues.md`: one the change fixed goes.

## 2. Edit in a clone of pesu-dev/skills

```bash
git clone https://github.com/pesu-dev/skills.git /path/outside/the/repo/skills
cd /path/outside/the/repo/skills
git fetch origin && git switch -c docs/auth-<slug> origin/main
```

Start from `origin/main` in a clone with no one else's work in it. Paths there start at that
repository's root (`auth/skills/<name>/SKILL.md`, `auth/docs/<name>.md`, `auth/agents/<role>.md`,
`auth/AGENTS.md`), but the text itself writes them as an agent in pesu-auth sees them:
`.agents/pesudev-skills/auth/docs/<name>.md` for a reference doc, `docs/<name>.md` for pesu-auth's
own docs.

- **Wrap prose by hand at 100 columns.** mdformat keeps lines as written, so nothing else will:
  `git diff -U0 origin/main -- '*.md' | grep '^+.\{101,\}'` lists the long lines you added, and only
  tables, code and links among them may stay.
- **Keep table cells within their column.** mdformat pads every cell to the widest in its column, so
  one wider cell rewrites every row of the table. Reword to fit, or let it re-pad and say so in the
  PR.
- **Quote only what `dev` has.** Every path, test and code name you write in backticks must exist in
  pesu-auth; write an example as a placeholder (`test_<behaviour>`), which the check skips.
- **Write pesu-auth's issues and PRs as `pesu-dev/auth#N`.**
- **A new skill** is `auth/skills/<name>/SKILL.md` with `name` (its folder's name) and `description`
  frontmatter, plus a row in `AGENTS.md`'s Skills table. A new doc or role is listed the same way.
- **`address-review` is shared.** `auth/skills/address-review` is a link to `common/skills/`, so a
  change to it reaches every project. Keep pesu-auth's own names out of it.

## 3. Check it

```bash
uvx pre-commit run --all-files                                            # what CI's Pre-Commit Checks runs
python .github/scripts/check_references.py auth /path/to/a/clone/of/auth  # what CI's Reference Checks runs
```

The reference check reads every inline code span under `auth/` and fails on a path, a test name or a
code name that the pesu-auth clone does not have; check it against `dev`. Fix the reference. Only a
name that is right as it is, such as an example or a file in another repository, goes in
`.github/scripts/check_references.allow`, under a comment that says why.

Then read every changed file once more, whole, against the code it describes.

## 4. Try it inside pesu-auth

```bash
cd /path/to/auth                                        # on dev, nothing uncommitted
git -C .agents/pesudev-skills fetch origin docs/auth-<slug>
git -C .agents/pesudev-skills checkout FETCH_HEAD
uv run python scripts/sync_agents.py --check            # fails when the roles' frontmatter changed: section 6
SKIP=pytest uv run pre-commit run --all-files           # SKIP=pytest: the hook would make live PESU logins
uv run pytest tests/unit -q
git submodule update .agents/pesudev-skills             # back to the pinned commit
git status --short                                      # must print nothing
```

Run every command the change adds or edits, such as a verify block or a `curl`, against what it
describes, and check that its output shows what the text says it shows.

## 5. Open the pull request in pesu-dev/skills

```bash
git push -u origin HEAD
gh pr create --repo pesu-dev/skills --base main --head docs/auth-<slug> \
  --title "docs(auth): <what changes>" --body-file /path/outside/the/repo/pr.md
```

The branch is one of pesu-dev/skills' own, not `main`, and the PR targets `main`; its origin check
fails anything else. The description says what pesu-auth change made the material stale
(`pesu-dev/auth#N`), what each file now says, what sections 3 and 4 ran, and anything left over. One
of the auth maintainers has to approve it (`.github/CODEOWNERS`), and nobody reviews it again here.

## 6. Bump the submodule here

Once the pesu-dev/skills PR merges, the Update agent skills workflow opens the bump here within
minutes ("Submodule bumps" in `.agents/pesudev-skills/auth/docs/ci-cd.md`). Look for it first:

```bash
gh pr list --repo pesu-dev/auth --head chore/bump-agent-skills --state all --limit 3
gh run list --repo pesu-dev/auth --workflow update_skills.yml --limit 3
```

The pull request's title names the pesu-dev/skills commit. If there is one for the merged commit or
a later one, it merges itself once its CI passes, and nothing is left to do: never push to its
branch, which stops the merge. If its CI fails, find out why (`fix-ci`): a flaky failure needs only
a re-run, and anything the change broke is fixed in pesu-dev/skills, which updates the pull request.
If there is none, ask the maintainer to start the workflow
(`gh workflow run update_skills.yml --repo pesu-dev/auth --ref dev`). Only if that fails, open the
bump by hand:

```bash
git fetch origin && git switch -c chore/update-agent-skills origin/dev
git -C .agents/pesudev-skills fetch origin main
git -C .agents/pesudev-skills checkout <merged-commit>
git add .agents/pesudev-skills
uv run python scripts/sync_agents.py                    # changes .github/agents/ only if the roles' frontmatter did
git add .github/agents
git commit -m "chore: update the agent skills to pesu-dev/skills <short-sha>"
```

Then `bump-version`: only the automatic bumps are exempt, so this PR raises the minor version like
any other. Then `open-pull-request`, titled like the commit, with a description that lists the
pesu-dev/skills PRs it brings in (`pesu-dev/skills#N`) and what each changes. If the branch name is
taken on `origin`, add the short SHA to it.

## Never

- Edit `AGENTS.md`, `.agents/` or `.github/agents/` in pesu-auth by hand.
- Push to pesu-dev/skills' `main`, or to a branch you did not create.
- Describe behaviour that pesu-auth's `dev` does not have yet.
- Leave the submodule on your branch after section 4.
