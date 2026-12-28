---
name: change-workflow
description: Change pesu-auth's GitHub Actions - the CI checks and the job that collects them, the commits CI makes on pull requests, the assignment check, the staging and production deploys, the skills update, Copilot's setup - or the scripts they run, without losing a required check, giving a pull request's code a token, or breaking a run that nobody can try from a branch. Use for any edit in .github/workflows or .github/scripts, and to add or remove a check.
---

# Changing a workflow

**Ask first**, unless the task is about the workflow: a mistake here can deploy, publish or merge.
For a check that is red, load `fix-ci`: the workflow is rarely what is wrong.

Read `.agents/pesudev-skills/auth/docs/ci-cd.md`, and the comments in the workflow itself.

## 1. Which one, and can you try it?

| Workflow                    | Runs                                                                         | On your pull request                |
| --------------------------- | ---------------------------------------------------------------------------- | ----------------------------------- |
| `ci_checks.yml`             | On a pull request, in the merge queue, and on `dev`                          | Yes, your version                   |
| `assignment_check.yml`      | On a pull request, also when its description changes, and in the merge queue | Yes, your version                   |
| `copilot-setup-steps.yml`   | On a pull request that changes it, and before Copilot's agent                | Yes. Copilot uses `dev`'s           |
| `deploy_staging.yml`        | After CI passed on `dev`                                                     | No. The first run is the merge      |
| `refresh_pull_requests.yml` | When a merge changes `pyproject.toml`, as nearly every merge does            | No. The first run is the merge      |
| `update_skills.yml`         | Started by pesu-dev/skills, or after CI on its own branch                    | No                                  |
| `deploy_prod.yml`           | By hand, from `dev`                                                          | No. The first run is a real release |

## 2. Names that others depend on

- **`Greenlight - CI checks`** and **`Assigned to issue`** are the checks that the ruleset of `dev`
  and `main` requires, by these names. If one is renamed or does not run, nothing can merge. So both
  workflows keep their `merge_group` trigger, and neither gets a `paths` filter.
- **`CI Checks`** is the name that `deploy_staging.yml` and `update_skills.yml` wait for. Renaming
  it stops both, without an error. `deploy_prod.yml` and the README's badge use the file's name.
- `build_push_image.yml` and `deploy_render.yml` belong to pesu-dev/actions, and other projects use
  them, at `@v1`. A change there is a pull request there, and then a maintainer moves the tag.
- A ruleset, a secret, a variable or an environment is a maintainer's to change. If the merge needs
  one, that goes first in the PR's notes.

## 3. Adding a job to CI Checks

It counts only when all three are done:

1. `needs: [push_files]`, and the same `if:` as `pre_commit` has. Without that `if:`, GitHub skips
   the job whenever `generate_files` was skipped, or runs it on a commit that CI has just replaced.
1. Its id in the `needs` of `greenlight`.
1. Its result in `CHECK_RESULTS`, there too.

`greenlight` fails on a job that was skipped, except the image build outside a pull request. So a
check that has nothing to do in the merge queue runs and passes there, as `pr_source_checker` does.
`generate_files` is left out on purpose: if it fails, the checks after it say what is out of date.

## 4. Writing it

- **Code from a pull request never gets a token that can write to the repository.** A branch runs
  its own version of the workflows, before anybody has reviewed it. `generate_files` runs that code
  without secrets, and `push_files` has the app's token and runs none of it. Keep them apart.
- The smallest `permissions`: `contents: read` for the workflow, more only on the job that needs it.
  The app's token gets only what its step needs, such as `permission-contents: write`.
- What `GITHUB_TOKEN` pushes starts no CI. A job that has to start it uses the app.
- Text from an event, a branch name or a title goes through `env:`, quoted in the script.
- `set -euo pipefail` in a block of more than one command. Without it, a failure in the middle of a
  pipe passes.
- Logic belongs in a script with tests, not in YAML: `.github/scripts/<name>.py` and
  `tests/unit/test_<name>.py`. mypy and the 100% coverage gate include it.
- Most of those scripts, and `scripts/sync_agents.py`, run on the runner's own `python3` before
  anything is installed, so they import only the standard library and each other.
- The test job logs in to PESU Academy. No second job and no matrix may run the live tests: they
  would log in at the same time. The service ships on one Python version, so CI tests one.
- A condition that can be false says so in the log (`::notice::`, `::warning::`). A step that
  silently does nothing is found months later.
- `concurrency`: a deploy, a merge or a push to a branch is never cancelled. Where every waiting run
  has work of its own, add `queue: max`: by default, GitHub keeps only the newest.
- An action's version is the same in every workflow. `astral-sh/setup-uv` has no tag for a major
  version, so it is named in full. `update-dependencies` lists where Python's version is.
- GitHub hides a secret's value wherever it appears in a log, so a very short one makes versions and
  counts unreadable. What is not secret is a variable.
- A comment says why, in a line or two. The rest of the reasoning goes in the PR.
- Settled, so do not add it on the side: actions pinned to commits, images pinned to digests,
  scanners, signing, and Dependabot for packages (pesu-dev/auth#207, pesu-dev/auth#209 and
  pesu-dev/auth#210, closed as not planned).

## 5. Prove it

1. `uvx --from actionlint-py actionlint`. It does not know `client-id` (it asks for `app-id`) and
   `queue` yet: those messages are not problems.
1. Each script with its unit tests, and once with `python3` and the inputs that the workflow gives
   it.
1. Each changed `run:` block in a shell, with invented inputs: the good case, each failure, and an
   empty value. On a Mac, use a Linux container, since options such as `cp -t` do not exist there.
1. On the pull request, read the run, not its colour: did the job run, and do what you meant? Every
   push logs in to PESU Academy again, so try it locally first and push once.
1. For a check that has no script: break what it checks, in a commit on your branch, and see it
   fail. Then revert it, and link both runs in the PR.
1. For a workflow that runs only after the merge: say "not run" in the PR, what a maintainer should
   look at in its first run, and how to undo it. Do not start it.
1. The version is raised as for any change (`bump-version`).

Then the repository's `docs/development.md` (what CI runs, and how to run it locally) or
`docs/deployment.md`, and `.github/CONTRIBUTING.md` if contributors notice it. Note in the PR that
`.agents/pesudev-skills/auth/docs/ci-cd.md` needs the change (`update-agent-skills`).
`security-review` before the PR.

## Never

Make a check pass by asking less of it, give unreviewed code more access than it has today, print a
secret or a whole environment, or push a workflow change together with something else.
