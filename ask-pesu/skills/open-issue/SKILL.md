---
name: open-issue
description: Write an ask-pesu GitHub issue in the layout the repository's issues already use - a beginner issue with a step-by-step guide, a feature issue with acceptance criteria, or a proposal for a maintainer to decide - with the fixed footer and labels, or rewrite one that has gone out of date. Use whenever you are asked to raise, draft or update an issue in pesu-dev/ask-pesu. Creates or edits only when the human asks.
---

# Writing an issue for ask-pesu

Most issues are written for students. They follow a few fixed layouts, so copy one.

| Action                                                | When                                     |
| ----------------------------------------------------- | ---------------------------------------- |
| Search, read the code, draft the issue and show it    | Always                                   |
| Create it, or edit an existing issue's body or labels | Only when the human asks in this session |
| Assign, close, lock or transfer, or decide a proposal | Never                                    |

Problems you notice while doing something else go in your report, not in the tracker. Write drafts
to a file outside the repository. A vulnerability is never an issue (`.github/SECURITY.md`).

## 1. Before writing

```bash
gh issue list --repo pesu-dev/ask-pesu --search "<keywords>" --state all
gh pr list --repo pesu-dev/ask-pesu --search "<keywords>" --state all
gh label list --repo pesu-dev/ask-pesu --limit 50
```

- **Already open?** Update that one. **Closed, or in `docs/decisions/` or
  `.agents/pesudev-skills/ask-pesu/docs/settled-questions.md`?** Say what has changed since, or do
  not write it.
- **Prove the problem on `origin/dev`.** Run the code it blames. An issue with a false premise costs
  a student a weekend. Every path, function, setting and command must exist there.
- **Nothing private:** no key, cluster URL, or question copied from the logs.

## 2. Pick the layout

| Layout   | For                                                     | Copy                                         | Labels                               |
| -------- | ------------------------------------------------------- | -------------------------------------------- | ------------------------------------ |
| Beginner | A small change that a guide can lead a newcomer through | pesu-dev/ask-pesu#117, pesu-dev/ask-pesu#200 | `good first issue`, a type, an area  |
| Feature  | A larger change for someone who knows the code          | pesu-dev/ask-pesu#141, pesu-dev/ask-pesu#131 | A type, and areas                    |
| Proposal | Something a maintainer has to decide first              | pesu-dev/ask-pesu#224, pesu-dev/ask-pesu#126 | `enhancement`, `question`, and areas |

Types: `bug`, `enhancement`, `documentation`. Areas: `api`, `db`, `rag`, `frontend`,
`tests and ci/cd`, `performance`, `security`. `duplicate`, `invalid` and `wontfix` are a
maintainer's. The forms in `.github/ISSUE_TEMPLATE/` are for reports from users.

### Beginner

1. `> 🌱 **This is a beginner-friendly issue.**`, what they will learn, and "Ask questions in the
   comments at any point."
1. `> ⚠️ **Who can take this issue**`, with one bullet, `**Anyone.**`, that says what they need:
   nothing, `ENV=test`, a read-only key, or an `HF_TOKEN`.
1. `## The problem`: what is wrong, with files and the code quoted.
1. `## What you'll change`, if it is not obvious.
1. `## Step-by-step guide`, as `### Step N: ...`: see it, change it, check for the same mistake
   elsewhere, verify. Every command can be pasted and has been run.
1. `## Done when`: a checklist.
1. `## How to contribute`.

### Feature

`## Summary`, `## Background` if it is needed, `## Proposed change` (numbered, naming files and both
sides of each pair), `## Watch out for`, `## Acceptance criteria` (a checklist that says how each is
shown), `## Related`, `## How to contribute`. For a retrieval change, the criteria include the
measurement (`measure-retrieval`), and what happens if it shows no difference.

### Proposal

`## Summary`, `## Why this is a question` (with the decision it touches), `## Proposal`,
`## Acceptance criteria` starting with "A maintainer decides here ...". If someone could take it
once it is decided, `## How to contribute`.

### The footer

Every layout ends with this. Put the issue's own number in once it exists:

```markdown
## How to contribute

- Comment on this issue to say you're taking it, so two people don't build the same thing.
- Read [`CONTRIBUTING.md`](https://github.com/pesu-dev/ask-pesu/blob/dev/.github/CONTRIBUTING.md) first. It covers getting write access to push your branch here (forks are not accepted), setting up with `uv`, the environment variables, and the rules for shared files.
- Branch from `dev`, push the branch to this repository, and open the PR against **`dev`** with a [Conventional Commit](https://www.conventionalcommits.org/) title and `Closes #<this issue>` in the description.
- `uv run pre-commit run --all-files` and `uv run python scripts/check_duplication.py` must pass. For frontend changes, `npm run typecheck` and `npm test` in `services/api/frontend/` must pass too.
- Update `docs/` and code comments in the same PR as the behaviour they describe, following the [comment rules](https://github.com/pesu-dev/ask-pesu/blob/dev/.github/CONTRIBUTING.md#comments-and-documentation).
- Never commit `.env`, and never paste a key, token or Reddit secret into an issue, a PR or a screenshot. Contributors are given a **read-only** key to `ask-pesu-prod`; if your change has to write to Qdrant, ask a maintainer for a read-write key to `ask-pesu-dev`.
```

Use this text, not the footer of an old issue.

## 3. Create it

```bash
gh issue create --repo pesu-dev/ask-pesu --title "<title>" --body-file <file> --label "bug" --label "api" \
  --project "PESU Dev Megaboard"
gh issue edit <n> --repo pesu-dev/ask-pesu --body-file <file>        # with the number filled in
gh issue view <n> --repo pesu-dev/ask-pesu                           # read it back
gh issue view <n> --repo pesu-dev/ask-pesu --json projectItems       # is it on the board?
```

Every new issue goes on the organisation's project board, **PESU Dev Megaboard**, issues in
pesu-dev/skills included. If it is not there, add it with
`gh project item-add 4 --owner pesu-dev --url <issue URL>`.

These commands need the `project` scope. Without it, `gh issue create --project` says the board is
not found and creates nothing, and `gh issue view` lists no project items even for an issue that is
on the board. Ask the human to run `gh auth refresh -s project`. If they can't, create the issue
without `--project`, and report it as not on the board yet.

The title is an imperative in sentence case that says what will be different, with no `feat:` and no
full stop. A proposal starts with "Proposal:".

## 4. Rewriting an old one

Save the current body first. Check **all** of it against `dev`, not only the part you were asked
about. Edit in place, and put this at the top:

```markdown
> 🔄 **Updated** (YYYY-MM-DD). <What is done, what is still open, what changed.> The original is in the edit history.
```

Fetch the body again just before saving, in case somebody edited it. If someone has claimed the
issue, tell the human.

## 5. Problems in the agent material

Those are issues in pesu-dev/skills: short, with a `File | Line | Now says | Should say` table, a
`docs(ask-pesu): ...` title, and references written as `pesu-dev/ask-pesu#N`.

## Output

The URL, or the draft if you were not asked to create it. The layout, labels, whether it is on the
board, the duplicates you looked for, how you confirmed the problem, and what is left for a
maintainer.
