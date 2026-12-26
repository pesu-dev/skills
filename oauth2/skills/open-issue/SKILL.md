---
name: open-issue
description: Write a PESU OAuth2 GitHub issue that somebody can act on - a bug with its reproduction, a feature with acceptance criteria, or a proposal for the maintainer to decide - or rewrite one that has gone out of date. Use whenever you are asked to raise, draft or update an issue in pesu-dev/oauth2. Creates or edits only when the human asks.
---

# Writing an issue for PESU OAuth2

| Action                                                | When                                     |
| ----------------------------------------------------- | ---------------------------------------- |
| Search, read the code, draft the issue and show it    | Always                                   |
| Create it, or edit an existing issue's body or labels | Only when the human asks in this session |
| Assign, close, lock or transfer, or decide a proposal | Never                                    |

**A vulnerability is never an issue.** Neither is a hint of one, such as "this route does not check
...". Tell the human, and point to `.github/SECURITY.md`.

Problems you notice while doing something else go in your report, not in the tracker.

## 1. Before writing

```bash
gh issue list --repo pesu-dev/oauth2 --search "<keywords>" --state all
gh pr list --repo pesu-dev/oauth2 --search "<keywords>" --state all
```

- **Already open?** Update that one. **Settled?** The specs and
  `.agents/pesudev-skills/oauth2/docs/settled-questions.md` say so. Then say what has changed since,
  or do not write it.
- **Prove the problem on `origin/main`.** Every path, function and command you name must exist
  there, and the reproduction must have been run.
- **Nothing private**: no name, PRN, `sub`, token, secret or real `client_id`. Screenshots show
  invented data.

## 2. Pick the layout

**Bug** (label `bug`), after the form in `.github/ISSUE_TEMPLATE/bug_report.yaml`:

1. What happens, in a sentence or two, and what should happen.
1. How to reproduce it: a request with its answer, or the steps on a page.
1. Where it comes from, with files and lines, if you found it.
1. Who is affected, and whether there is a way around it.
1. `## Done when`: a checklist.

**Feature** (label `enhancement`): `## Summary`, `## Background` if it is needed,
`## Proposed change` (numbered, naming files), `## Watch out for` (gates, apps that would break,
stored data), `## Acceptance criteria` with the test for each, `## Related`.

**Proposal** (labels `enhancement` and `question`): `## Summary`, `## Why this needs a decision`,
with the spec it touches, `## Options` with what each costs, `## Recommendation`. It ends with who
has to decide.

Add `good first issue` only when somebody new could finish it with what the issue says, without
access to a cluster or a PESU Academy account.

End a bug or feature with this:

```markdown
## How to contribute

- Comment here to say you're taking it, so two people don't build the same thing.
- Read [`CONTRIBUTING.md`](https://github.com/pesu-dev/oauth2/blob/main/.github/CONTRIBUTING.md) first. It covers getting write access to push your branch here (forks are not accepted) and setting up.
- Branch from `main`, raise `version` in `package.json`, and open the PR against **`main`** with `Closes #<this issue>` in the description.
- Never put a password, token, secret or real student's data in an issue, a PR or a screenshot.
```

## 3. Create it

```bash
gh issue create --repo pesu-dev/oauth2 --title "<title>" --body-file <file outside the repository> --label "bug" \
  --project "PESU Dev Megaboard"
gh issue edit <n> --repo pesu-dev/oauth2 --body-file <file>        # with its own number filled in
gh issue view <n> --repo pesu-dev/oauth2                           # read it back
gh issue view <n> --repo pesu-dev/oauth2 --json projectItems       # is it on the board?
```

Every new issue goes on the organisation's project board, **PESU Dev Megaboard**, issues in
pesu-dev/skills included. If it is not there, add it with
`gh project item-add 4 --owner pesu-dev --url <issue URL>`.

These commands need the `project` scope. Without it, `gh issue create --project` says the board is
not found and creates nothing, and `gh issue view` lists no project items even for an issue that is
on the board. Ask the human to run `gh auth refresh -s project`. If they can't, create the issue
without `--project`, and report it as not on the board yet.

The title starts with `[Bug]:` or `[Feature]:`, as the forms' do, or `[Proposal]:`. Then it says what
is wrong, or what will be different, in sentence case and without a full stop.

## 4. Rewriting an old one

Save the current body first. Check **all** of it against `main`, not only the part you were asked
about. Edit in place, and start with one line that says what changed and when. If someone has
claimed the issue, tell the human.

Problems in the agent material are issues in pesu-dev/skills, titled `docs(oauth2): ...`.

## Output

The URL, or the draft if you were not asked to create it. The labels, whether it is on the board,
the duplicates you looked for, how you confirmed the problem, and what is left for a maintainer.
