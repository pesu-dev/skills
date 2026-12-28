---
name: update-agent-skills
description: Keep PESU OAuth2's agent material in step with the code - find what a merged change made stale in AGENTS.md, the skills, the roles and the reference docs, fix it with a pull request to pesu-dev/skills, and see it arrive here. Use after a merged change that the material describes, when the material is wrong, or when an update did not arrive.
---

# Updating the agent skills

`AGENTS.md`, the skills, the roles and the reference docs live in pesu-dev/skills, under `oauth2/`,
and reach this repository through the `.agents/pesudev-skills` submodule. Never edit `AGENTS.md`,
`.agents/` or `.github/agents/` here.

| Situation                                         | Do                                                                  |
| ------------------------------------------------- | ------------------------------------------------------------------- |
| Your open PR changes something the material names | Note it in the PR. Fix the material after the merge                 |
| The material is wrong about `main` today          | Sections 1 to 5                                                     |
| A pesu-dev/skills PR merged and did not arrive    | Section 5                                                           |
| Working autonomously                              | List what is stale in your report. Open these PRs when a human asks |

The material describes `main`, and is checked against `main`, so write it after the change has
merged. **pesu-dev/skills is public**: a security problem never goes there, not even as a known
issue.

## 1. Find what is stale

```bash
gh pr diff <n> --repo pesu-dev/oauth2
git -C .agents/pesudev-skills fetch origin main
git -C .agents/pesudev-skills grep -n "<old name>" FETCH_HEAD -- oauth2 common README.md
```

Search for every name that was renamed, removed or redefined: files, functions, routes, scopes,
variables, workflows, checks. Then search for what has no name: counts, orders, lifetimes, limits,
and sentences about the old behaviour. A fixed defect leaves
`.agents/pesudev-skills/oauth2/docs/known-issues.md`. A new decision joins
`.agents/pesudev-skills/oauth2/docs/settled-questions.md`. The script next to `run-locally` uses the
routes and collections: if those changed, run it.

## 2. Edit in a clone of pesu-dev/skills

```bash
git clone https://github.com/pesu-dev/skills.git <folder outside this repository>
cd <that folder>
git switch -c docs/oauth2-<slug> origin/main
```

- Write paths as an agent here sees them, from the root: `src/lib/oidc/jwt.ts`, not a shorter form,
  and `.agents/pesudev-skills/oauth2/docs/<name>.md` for a reference doc. Write routes with their
  leading slash: `/oauth2/token`.
- Quote only names that `main` has. An example is a placeholder: `<name>`.
- Issues and PRs of this repository are `pesu-dev/oauth2#N`.
- Wrap prose at 100 columns. Keep it short: agents read all of it. What the specs or the README here
  already say needs a pointer, not a copy.
- A new skill is `oauth2/skills/<name>/SKILL.md` with `name` and `description`, and a row in
  `AGENTS.md`. A new role or doc is listed there too.
- `oauth2/skills/address-review` is a link to `common/skills/`: a change to it reaches every
  project, so keep this one's names out of it.

## 3. Check it

```bash
uvx pre-commit run --all-files
python .github/scripts/check_references.py oauth2 <a clone of oauth2 at main>     # Python 3.10 or later
```

The second fails on a path or a code name that oauth2 does not have. Correct the reference. Only a
name that is right as it stands goes in `.github/scripts/check_references.allow`, with the reason.

Run every command you added or changed. To try the material here before it merges:

```bash
git -C .agents/pesudev-skills fetch origin docs/oauth2-<slug>
git -C .agents/pesudev-skills checkout FETCH_HEAD
node scripts/sync_agents.mjs --check                # fails if a role's frontmatter changed: expected
git submodule update .agents/pesudev-skills         # put it back
```

## 4. Open the pull request there

```bash
git push -u origin HEAD
gh pr create --repo pesu-dev/skills --base main --title "docs(oauth2): <what changes>" --body-file <file>
```

Say which change made it stale (`pesu-dev/oauth2#N`), and what you ran. An oauth2 maintainer
approves it there. Nobody reviews it again here.

## 5. See it arrive

When the merge changed `oauth2/` or `common/`, Update agent skills opens a pull request here within
minutes, and merges it once the checks pass. No other change there opens one.

```bash
gh pr list --repo pesu-dev/oauth2 --head chore/bump-agent-skills --state all --limit 3
gh run list --repo pesu-dev/oauth2 --workflow update_skills.yml --limit 3
```

- **Open, checks red:** find out why (`fix-ci`). Fix the cause in pesu-dev/skills. Never push to
  that branch: it stops the merge.
- **Open, checks green:** the latest run says why it did not merge.
- **None:** ask a maintainer to start it:
  `gh workflow run update_skills.yml --repo pesu-dev/oauth2 --ref main`.
- **The workflow itself is broken:** move the submodule by hand, on a branch from `origin/main`:
  check out the merged commit in `.agents/pesudev-skills`, `git add` it, run
  `node scripts/sync_agents.mjs`, add `.github/agents`, and commit
  `chore: update the agent skills to pesu-dev/skills <short sha>`.
