---
name: change-workflow
description: Change ask-pesu's GitHub Actions - the pull request checks, the image build, the deploys to the Spaces, the skills update, Copilot's setup - or the action and scripts they use, without losing a required check, exposing a credential or adding a trigger that never fires. Use for any edit in .github/workflows, .github/actions or .github/scripts, and to add a check.
---

# Changing a workflow

**Ask first**, unless the task is about the workflow: a mistake here can deploy or merge. For a
check that is red, load `fix-ci`: the workflow is rarely what is wrong.

Read `docs/ci-cd.md`, which describes every workflow, and "Rules for workflows" in
`.agents/pesudev-skills/ask-pesu/docs/security.md`.

## 1. Can you try it?

| Workflow                                          | On your pull request                                                                                     |
| ------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `source.yaml`, `pre-commit.yaml`, `contract.yaml` | Yes, your version, and again in the merge queue                                                          |
| `frontend.yaml`, `copilot-setup-steps.yml`        | Yes, if the pull request changes the file. Copilot itself uses `dev`'s                                   |
| `docker.yaml`                                     | No. A maintainer can start it on your branch, but its db container writes to `ask-pesu-dev`              |
| `deploy-dev-api.yaml`                             | No. The first run is the merge, and it deploys. That happens at every merge, also one of a workflow only |
| `deploy-prod.yaml`, `update_skills.yaml`          | No                                                                                                       |

## 2. Names that others depend on

- The ruleset of `dev` requires **`validate-pr-origin`, `pre-commit-checks` and `contract`**. These
  are the ids of the jobs, which have no `name:`: adding one renames the check, and then nothing can
  merge. Their workflows keep the `merge_group` trigger and never get a `paths` filter. For that
  reason, `frontend` cannot be required.
- **No job collects the others.** A new check blocks a merge only once a maintainer adds it to the
  ruleset. Its workflow then also belongs in the `workflow_run` list of `update_skills.yaml`, or an
  update for which it finishes last waits for the daily run. A new step in `contract.yaml` needs
  neither.
- `docker.yaml` waits for the workflow name `Pre-Commit Checks`, and `update_skills.yaml` for that
  one, `Contract Checks` and `Enforce PR Origin Policy`. Renaming one stops them without an error.
- The files copied into a service before it is built are listed in
  `.github/actions/deploy-space/action.yml`, in `contract.yaml`, in `docker.yaml` (only those an
  image needs) and under "Rollback" in `docs/ci-cd.md`. Change all of them.
- A ruleset, a secret, a variable or a Space's setting is a maintainer's to change. If the merge
  needs one, that goes first in the PR's notes.

## 3. Writing it

- **A trigger that cannot match looks right when you read it.** One here never fired, for months.
  Name the event that will match, and check that each field the condition reads is in that event. In
  a `workflow_run`, `head_branch` is the branch of the run before it: for a pull request that is
  never `dev`.
- The smallest `permissions`, and no secret in a workflow that runs on pull requests.
- What `GITHUB_TOKEN` pushes starts no workflow. `update_skills.yaml` uses the app for that reason.
- `set -euo pipefail` in a new block of more than one command. Without it, a failure in the middle
  of a pipe passes.
- Nothing but `deploy-prod.yaml` deploys the db
  (`docs/decisions/0010-db-deploys-only-to-production.md`).
- Files end in `.yaml`. `copilot-setup-steps.yml` is the exception: Copilot looks for that name.
- Comments state what a step does (`.agents/pesudev-skills/ask-pesu/docs/conventions.md`). The
  reasoning goes in the PR.

## 4. Prove it

1. `uvx --from actionlint-py actionlint`. `run-checks` says which of its messages are not problems.
1. Each changed `run:` block in a shell, with invented inputs: the good case, each failure, and an
   empty value.
1. For a check: break what it checks and see it fail, with the same command locally or in a commit
   on your branch that you revert. Give both results in the PR.
1. For a workflow that runs only after the merge: say "not run" in the PR, what a maintainer should
   look at in its first run, and how to undo it. Do not start it.

Then the tables in `docs/ci-cd.md`, and a note in the PR that
`.agents/pesudev-skills/ask-pesu/docs/ci-cd.md` needs the change (`update-agent-skills`).
`security-review` before the PR.

## Never

Make a check pass by asking less of it, give unreviewed code more access than it has today, print a
secret or a whole environment, or push a workflow change together with something else.
