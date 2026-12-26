---
name: update-agent-skills
description: Keep ask-pesu's agent material in step with the code - find what a merged change made stale in AGENTS.md, the skills, the roles and the reference docs, fix it with a pull request to pesu-dev/skills, and see it arrive here. Use after a merged change that the material describes, when the material is wrong, or when an update did not arrive.
---

# Updating the agent skills

`AGENTS.md`, the skills, the roles and the reference docs live in pesu-dev/skills, under
`ask-pesu/`, and reach this repository through the `.agents/pesudev-skills` submodule. Never edit
`AGENTS.md`, `.agents/` or `.github/agents/` here.

| Situation                                         | Do                                                                  |
| ------------------------------------------------- | ------------------------------------------------------------------- |
| Your open PR changes something the material names | Note it in the PR. Fix the material after the merge                 |
| The material is wrong about `dev` today           | Sections 1 to 5                                                     |
| A pesu-dev/skills PR merged and did not arrive    | Section 5                                                           |
| Working autonomously                              | List what is stale in your report. Open these PRs when a human asks |

The material describes `dev`, and is checked against `dev`, so write it after the change has merged.

## 1. Find what is stale

```bash
gh pr diff <n> --repo pesu-dev/ask-pesu
git -C .agents/pesudev-skills fetch origin main
git -C .agents/pesudev-skills grep -n "<old name>" FETCH_HEAD -- ask-pesu common README.md
```

Search for every name that was renamed, removed or redefined: files, functions, settings, events,
workflows, checks. Then search for what has no name: counts ("six pairs"), orders, defaults, and
sentences about the old behaviour. A fixed defect leaves
`.agents/pesudev-skills/ask-pesu/docs/known-issues.md`. A new decision joins
`.agents/pesudev-skills/ask-pesu/docs/settled-questions.md`. The scripts next to `compare-answers`
and `measure-retrieval` call functions of `services/api/app/rag.py`: if those changed, run the
scripts.

## 2. Edit in a clone of pesu-dev/skills

```bash
git clone https://github.com/pesu-dev/skills.git <folder outside this repository>
cd <that folder>
git switch -c docs/ask-pesu-<slug> origin/main
```

- Write paths as an agent here sees them, from the root: `services/api/app/rag.py`, not a shorter
  form, and `.agents/pesudev-skills/ask-pesu/docs/<name>.md` for a reference doc.
- Quote only names that `dev` has. An example is a placeholder: `<name>`.
- Issues and PRs of this repository are `pesu-dev/ask-pesu#N`.
- Wrap prose at 100 columns. Keep it short: agents read all of it. What `docs/` here already says
  needs a pointer, not a copy.
- A new skill is `ask-pesu/skills/<name>/SKILL.md` with `name` and `description`, and a row in
  `AGENTS.md`. A new role or doc is listed there too.
- `ask-pesu/skills/address-review` is a link to `common/skills/`: a change to it reaches every
  project, so keep this one's names out of it.

## 3. Check it

```bash
uvx pre-commit run --all-files
python .github/scripts/check_references.py ask-pesu <a clone of ask-pesu at dev>     # Python 3.10 or later
```

The second fails on a path or a code name that ask-pesu does not have. Correct the reference. Only a
name that is right as it stands goes in `.github/scripts/check_references.allow`, with the reason.

Run every command you added or changed. To try the material here before it merges:

```bash
git -C .agents/pesudev-skills fetch origin docs/ask-pesu-<slug>
git -C .agents/pesudev-skills checkout FETCH_HEAD
uv run python scripts/sync_agents.py --check        # fails if a role's frontmatter changed: expected
git submodule update .agents/pesudev-skills         # put it back
```

## 4. Open the pull request there

```bash
git push -u origin HEAD
gh pr create --repo pesu-dev/skills --base main --title "docs(ask-pesu): <what changes>" --body-file <file>
```

Say which change made it stale (`pesu-dev/ask-pesu#N`), and what you ran. An ask-pesu maintainer
approves it there. Nobody reviews it again here.

## 5. See it arrive

When the merge changed `ask-pesu/` or `common/`, Update agent skills opens a pull request here within
minutes, and merges it once the checks pass. No other change there opens one.

```bash
gh pr list --repo pesu-dev/ask-pesu --head chore/bump-agent-skills --state all --limit 3
gh run list --repo pesu-dev/ask-pesu --workflow update_skills.yaml --limit 3
```

- **Open, checks red:** find out why (`fix-ci`). Fix the cause in pesu-dev/skills. Never push to
  that branch: it stops the merge.
- **Open, checks green:** the latest run says why it did not merge.
- **None:** ask a maintainer to start it:
  `gh workflow run update_skills.yaml --repo pesu-dev/ask-pesu --ref dev`.
- **The workflow itself is broken:** move the submodule by hand, on a branch from `origin/dev`:
  check out the merged commit in `.agents/pesudev-skills`, `git add` it, run
  `uv run python scripts/sync_agents.py`, add `.github/agents`, and commit
  `chore: update the agent skills to pesu-dev/skills <short sha>`.
