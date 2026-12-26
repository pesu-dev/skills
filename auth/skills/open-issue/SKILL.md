---
name: open-issue
description: Write a pesu-auth GitHub issue in the layout the repository's issues already use - a beginner issue with a step-by-step guide, a contributor feature issue, a proposal for discussion or a maintainer follow-up - with the fixed callouts, closing steps, labels and project board, or rewrite an existing issue that has gone out of date. Use whenever you are asked to raise, open, file, draft or update an issue in pesu-dev/auth. Creates or edits an issue only when the human asks; never assigns, closes or locks one.
---

# Writing an issue for pesu-auth

Most of pesu-auth's issues are written for students, often before their first pull request, and
they all follow a few fixed layouts. An issue in its own shape stands out, and leaves out what a
contributor needs: who may take it, how to test it, and how to open the PR. Copy one of the layouts
below; do not invent one. `triage-issue` works *from* an issue, and `open-pull-request` opens the
PR that closes it.

## What you may do

| Action                                                                                                      | When                                                |
| ----------------------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| Search issues and PRs, read the code, draft the issue and show it                                           | Always                                              |
| Create the issue and put it on the project board, edit an existing issue's body, add labels or dependencies | Only when the human asks in this session            |
| Assign anyone, close, lock, pin or transfer an issue, decide a proposal for the maintainers                 | Never. Tell the human what is left for a maintainer |

An agent working autonomously (`.agents/pesudev-skills/auth/docs/autonomous-workflow.md`) does not
create issues: it lists what it found under "Open items" in its report, and in the PR's Additional
Notes.

Write the body to a file outside the repository, never in the clone. Report a security
vulnerability privately (`.github/SECURITY.md`), never in an issue.

## 1. Before writing

```bash
gh issue list --repo pesu-dev/auth --search "<keywords>" --state all    # already raised?
gh pr list --repo pesu-dev/auth --search "<keywords>" --state all       # already being fixed?
gh issue list --repo pesu-dev/auth --state all --limit 30                # recent ones to copy
git fetch origin && git show origin/dev:pyproject.toml | grep '^version'
```

- **Duplicates.** If an open issue already covers it, update that one (section 6) instead of
  opening another. Link a closed one from the new issue's Related section.
- **Read two or three recent issues of the layout you will use**, and copy their wording.
- **Facts come from `origin/dev`.** Every path, line number, function, test, setting and status
  you cite must exist there (`git show origin/dev:<path>`, `git grep <pattern> origin/dev`), not
  just in your checkout. Name the version you checked against when it matters.
- **Nothing private.** No password, token, `TEST_*` value, IP address, or a real student's name,
  SRN, PRN or profile, not even as an example: make one up
  (`.agents/pesudev-skills/auth/docs/security.md`).
- **References.** In pesu-dev/auth, `#N` links to this repository; write anything else in full
  (`pesu-dev/skills#N`). An issue in pesu-dev/skills writes `pesu-dev/auth#N`, because a bare `#N`
  there links to the skills repository.

## 2. Pick the layout

| Layout    | For                                                                             | Copy                   | Labels                                                 |
| --------- | ------------------------------------------------------------------------------- | ---------------------- | ------------------------------------------------------ |
| Beginner  | A well-scoped change a first-time contributor can finish by following a guide   | #259, #276, #220, #227 | `good first issue`, the type, and the area if one fits |
| Feature   | A larger change for a contributor who already knows the code base               | #184, #185, #213, #217 | the type, and the area if one fits                     |
| Proposal  | An idea that needs a maintainer's decision before anyone implements it          | #198, #199             | `enhancement`, `question`, and the area if one fits    |
| Follow-up | A maintainer's follow-up from a review or a release, not meant for first-timers | #273, #257             | the type, and the area if one fits                     |

Every issue also gets `frontend` or `backend` (section 5).

The forms in `.github/ISSUE_TEMPLATE/` are for people reporting a bug or asking for a feature from
outside the project. An issue written for a maintainer uses one of these layouts instead.

## 3. Callouts

Callouts are blockquotes at the very top, before the first heading, in this order. Use only the
ones that apply.

1. `> 🔄 **Updated for vX.Y.Z** (YYYY-MM-DD).`: only when an existing issue is rewritten
   (section 6).

1. `> 🌱 **This is a beginner-friendly issue.**`: beginner issues only. Say what the contributor
   will learn, then end with "Ask questions in the comments at any point."

1. Who can take it. A beginner issue always has the bulleted form, ending with the fixed "Wait
   until you're assigned" bullet:

   ```markdown
   > ⚠️ **Who can take this issue**
   >
   > - **PES University students only.** This change can be tested fully offline. Run the live tests too if you can, with your own PESU credentials in `.env`; if you didn't, say so in your PR. CI runs them on every pull request.
   > - **Wait until you're assigned.** Comment to ask for the issue, then wait for a maintainer to assign it to you before writing any code. PRs for unassigned issues are closed without review.
   ```

   Every issue is for PES University students, even when the change can be tested offline. Older
   issues still say "Anyone"; do not copy that. Swap the rest of the first bullet for the case at
   hand:

   - Docs only: "**PES University students only.** This change can be tested fully offline. Nothing
     in `app/` changes, so you don't need to run the live tests."
   - Needs a real account: "**PES University students only.** This change sits in the login path
     and has to be tested end to end against PESU Academy with real PESU credentials, which only PES
     University students have."
   - Needs a real profile value (#227): "**PES University students only.** The code and the tests
     work fully offline with synthetic profiles.", then a second bullet saying which value has to
     come from a real profile, and how to get it without sharing personal data.

   Add "**Wait for #N to be merged.**" or "**Do #N first.**", with the reason, when the issue
   builds on another.

   Feature and follow-up issues use one paragraph instead. When real credentials are needed:

   ```markdown
   > ⚠️ **PES University students only.** This change sits in the login path and has to be tested end to end against PESU Academy with real PESU credentials (see "Tests that need credentials" in `docs/testing.md`). Run the whole suite with your credentials in `.env` and paste the summary line into your PR. Every run makes real logins to PESU Academy, so run it when you need it, not in a loop.
   ```

   When they are not: "**PES University students only.** This change can be tested fully offline. CI
   runs the live tests on your PR."

   Older issues point to "Tests that need credentials" in `CONTRIBUTING.md`; that section is now
   in `docs/testing.md`.

1. `> 💬 **Check with a maintainer before starting.**`, followed by why, when the change could be
   breaking or is a policy choice (#184). One whose design needs approving first says
   `> 💬 **Needs a maintainer decision before implementation.**` and why (#189). A proposal says
   `> 💬 **Proposal: needs discussion and a maintainer decision before anyone implements it.**`

## 4. The layouts

### Beginner

- `## The problem`: what is wrong or missing today, with files and line numbers. When it lists
  several places, use a table (`File | Line | Now says`).

- `## What you'll build` or `## What you'll change`, when the result isn't obvious from the
  problem: an example of the result, the rules the solution must follow, and any table of values.

- `## Step-by-step guide`, one `### Step N: <what to do>` each: usually first Explore (the files to
  read and what to look at in each, and how to run the app), then one step per part of the change,
  then Write tests when code changes (a checklist, with `uv run pytest tests/unit -q`,
  `uv run python scripts/run_tests.py` and "Coverage must stay at 100%"), then See it work or Check
  (the commands and what to look for), and always this last step:

  ```markdown
  ### Step N: Open your PR

  - Bump the **minor** version in `pyproject.toml` (for example `5.16.0` → `5.17.0`), then run `uv lock`, and commit both files. CI checks this. If someone else's PR merges first, bump again from the new version.
  - Run `uv run pre-commit run --all-files` and fix anything it reports.
  - Push your branch to this repository (forks are not accepted; see [CONTRIBUTING](https://github.com/pesu-dev/auth/blob/dev/.github/CONTRIBUTING.md)) and open the PR against the **`dev`** branch.
  - Use a [Conventional Commit](https://www.conventionalcommits.org/) title, e.g. `docs: remove the deprecated Grafana dashboard`.
  - Write `Closes #<this issue>` in the PR description.
  ```

  The example version is `dev`'s and the next minor; the example title is the PR's.

- `## Done when`: a checklist of outcomes a reviewer can check, always ending with:

  ```markdown
  - [ ] Pre-commit passes, the version is bumped, and the PR is from a branch of this repository against `dev`
  ```

- `## Want to go deeper?`: "The repo has detailed guides in `.agents/pesudev-skills/auth/docs/`.
  Run `git submodule update --init` if the folder is empty.", then the one or two docs that matter
  for this issue and the skill that covers the change (`.agents/skills/<name>/SKILL.md`). An
  optional "Related:" line goes last.

### Feature

After the callouts:

- `## Summary`: what changes and why, in one or two paragraphs.
- `## Background` (or `## Why`): how the code behaves today, with paths, function names and what
  the docs say.
- `## Proposed change`: numbered steps with bold lead-ins, `### Part 1: …` sub-headings for a large
  change, the skill and reference doc to follow, and a Docs step that lists every doc to update.
- `## Tests`: a checklist of test cases.
- `## Acceptance criteria`: a checklist of outcomes.
- `## Related`, when other issues touch the same code.
- `## How to contribute`, always with these bullets:

```markdown
## How to contribute

- **Wait until you're assigned.** Comment to ask for this issue, then wait for a maintainer to assign it to you before writing any code. PRs for unassigned issues are closed without review.
- Read [`CONTRIBUTING.md`](https://github.com/pesu-dev/auth/blob/dev/.github/CONTRIBUTING.md) first. It covers getting write access to push your branch here (forks are not accepted), setting up with `uv`, and running the tests.
- Branch from `dev`, push the branch to this repository, and open the PR against **`dev`** with a [Conventional Commit](https://www.conventionalcommits.org/) title and `Closes #<this issue>` in the description.
- Bump the **minor** version in `pyproject.toml` and run `uv lock` (CI checks this). `uv run pre-commit run --all-files` must pass, and coverage must stay at 100%.
- Update the README, `app/docs/` and comments in the same PR as the behaviour they describe.
- Never log, print, store or echo a password or token, including in tests, PR descriptions and screenshots.
```

An issue that changes a workflow ends its Proposed change with a **House rules for workflow
changes:** list, copied from #209 or #210 after checking each rule against `.github/workflows/` on
`dev`: the required **Greenlight - CI checks** job, the shared workflows in pesu-dev/actions, and
that the PR's own checks test a workflow change. Repository settings that only a maintainer can
change go in a **Maintainer checklist:** next to it, and an acceptance criterion says the
maintainers have ticked it (#209).

### Proposal

After the 💬 callout: `## Summary`, `## The problem it solves`, `## Sketch`,
`## Questions to settle` (and `## The big trade-off` if there is one), and `## Next step`. A
proposal has no How to contribute section: nobody is assigned until a maintainer decides.

### Follow-up

`## Summary` (what is wrong now, and where it came from: "raised in review on #N"),
`## Why` if the summary does not already say, `## Proposed change` (or `## Proposed behavior`),
`## Things to settle`, `## Docs and tests` (or `## Acceptance criteria`) and `## Related`. Add the
⚠️ paragraph and the Feature layout's How to contribute section if a contributor may take it.

## 5. Labels

Use only labels that exist (`gh label list --repo pesu-dev/auth`); "GitHub Labels" in
`.github/CONTRIBUTING.md` explains most of them.

| Kind         | Labels                                                                       |
| ------------ | ---------------------------------------------------------------------------- |
| Side         | `frontend` or `backend`: exactly one, on every issue                         |
| Type         | `bug`, `enhancement`, `documentation`, `question`                            |
| Area         | `api`, `pesuacademy`, `authentication`, `student profile`, `tests and ci/cd` |
| Contribution | `good first issue` (beginner issues), `help wanted`                          |

`frontend` is the API Explorer page (`app/templates/playground.html`) and anything else users see in
the browser. `backend` is everything else, documentation, tests and CI included. When an issue
touches both, pick the side with most of the work.

`duplicate`, `invalid` and `wontfix` are a maintainer's triage decisions, and `dependencies` and
`submodules` are for Dependabot's PRs. The feature form asks for a `discussion-needed` label that
does not exist; it is not one to copy.

## 6. Rewriting an issue that has gone out of date

When an issue no longer matches the code, rewrite it in place rather than opening a new one, and
put a callout at the very top, above any older one:

```markdown
> 🔄 **Updated for v5.16.0** (2026-12-20). What is done, what is still open, and what changed. The original is in the edit history.
```

The version is `dev`'s, the one the whole issue was checked against. When only one rule changed and
the rest was not checked again, name what changed instead of a version, as the fork correction did
in #184 and 23 others:

```markdown
> 🔄 **Updated** (2026-12-20) for #267: … Only the parts that depended on forks changed; the original wording is in the edit history.
```

```bash
gh issue view <n> --repo pesu-dev/auth --json body -q .body > /path/outside/repo/<n>.md
# edit a copy, diff the two, then fetch the body again: if it changed meanwhile, start over
gh issue edit <n> --repo pesu-dev/auth --body-file /path/outside/repo/<n>-new.md
```

If the issue is assigned, tell the human, so the assignee can be told what changed.

## 7. Create it

Every new issue in a pesu-dev repository goes on the organisation's project board, **PESU Dev
Megaboard** (project 4). Look the board up first, in case it was renamed or replaced: it is the
open project in the list.

```bash
gh project list --owner pesu-dev                                         # open projects only
gh issue create --repo pesu-dev/auth --title "<title>" --body-file /path/outside/repo/issue.md \
  --label "backend" --label "documentation" --label "good first issue" \
  --project "PESU Dev Megaboard"
gh issue view <n> --repo pesu-dev/auth --json labels,projectItems         # read both back
gh project item-add 4 --owner pesu-dev --url <issue URL>                  # only if it is not on the board
```

- **Title:** sentence case, an imperative that says what will be different, with no Conventional
  Commit prefix and no full stop: "Remove the deprecated Grafana dashboard from the README and
  docs", "Return 504 instead of 502 when PESU Academy times out". A proposal starts with
  "Proposal:".
- **The issue's own number** (for `Closes #<this issue>`) is known only once it exists. Create it,
  then put the number in with `gh issue edit`. Do not guess it: issues and PRs share numbers.
- Read it back (`gh issue view <n> --repo pesu-dev/auth`) and check that the callouts, tables,
  checklists and labels came through. GitHub can drop labels without an error when the account may
  not set them; list any that are missing for a maintainer.
- **The board:** the issue's project items must name it, with the status `Backlog`. Do not count on
  the board adding issues by itself: it has missed several. Leave the priority and effort to a
  maintainer.
- **The `project` scope:** the board commands need it. Without it, `gh issue create --project` says
  the board is not found and creates nothing, and `gh issue view` lists no project items even for an
  issue that is on the board. Ask the human to run `gh auth refresh -s project`. If they can't,
  create the issue without `--project`, and list it as not on the board yet.

### Dependencies

When an issue cannot start until another is done, as pesu-dev/auth#186 waits for #185, record it on
GitHub as well as under Related: the issue then shows "Blocked by" in its sidebar, and
`triage-issue` finds it.

```bash
blocker=$(gh api repos/pesu-dev/auth/issues/<blocker> --jq .id)           # the issue's id, not its number
gh api -X POST repos/pesu-dev/auth/issues/<blocked>/dependencies/blocked_by -F issue_id="$blocker"
gh api repos/pesu-dev/auth/issues/<blocked>/dependencies/blocked_by --jq '.[].number'   # read it back
gh api -X DELETE repos/pesu-dev/auth/issues/<blocked>/dependencies/blocked_by/"$blocker"   # to remove it
```

The sidebar does not say why, so the issue does, under Related ("Blocked by #185: the retry needs
its timeouts").

## 8. An issue about the agent material

`AGENTS.md`, the skills, the roles and the reference docs come from pesu-dev/skills, so a problem
in them is an issue (or a PR) there, not here. Those issues are short, like pesu-dev/skills#13: a
paragraph of context; a `File | Line | Now says | Should say` table, with paths from that
repository's root (`auth/skills/<name>/SKILL.md`); and "**After the fix merges:** bump the
`.agents/pesudev-skills` submodule in pesu-dev/auth … with the usual version bump." The title is a
Conventional Commit (`docs(auth): …`), and the labels are `documentation`, `enhancement` or `bug`.
Write every pesu-auth reference as `pesu-dev/auth#N`. The issue goes on the board like any other,
but gets no `frontend` or `backend`: pesu-dev/skills does not have those labels.

```bash
gh issue create --repo pesu-dev/skills --title "docs(auth): …" --body-file /path/outside/repo/issue.md \
  --label documentation --project "PESU Dev Megaboard"
```

## Never

- Put a password, a token, an IP address or anyone's personal data in an issue.
- Describe a vulnerability in a public issue.
- Tell contributors to work on a fork: branches are pushed to pesu-dev/auth.
- Open a second issue for something an open issue or PR already covers.
- Promise a maintainer's decision, a review or a date.

## Output

The issue's URL, or the draft if you were not asked to create it; the layout and labels used;
whether it is on the board; the duplicates you checked; and what is left for a maintainer: assigning
it, labels you could not apply, or a decision the issue asks for.
