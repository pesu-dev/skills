---
name: change-workflow
description: Change PESU OAuth2's GitHub Actions - the CI checks, the staging and production deploys, image cleanup, the skills update, Copilot's setup - or the scripts they run, without losing a required check, widening a permission or breaking a run that nobody can try from a branch. Use for any edit in .github/workflows, .github/scripts or scripts/check_version_bump.mjs, and to add a check.
---

# Changing a workflow

**Ask first**, unless the task is about the workflow: a mistake here can deploy, publish or merge.
For a check that is red, load `fix-ci`: the workflow is rarely what is wrong.

Read `.agents/pesudev-skills/oauth2/docs/ci-cd.md`, and "Rules for workflows" in
`.agents/pesudev-skills/oauth2/docs/security.md`.

## 1. Which one, and can you try it?

| Workflow                  | Runs                                                              | On your pull request                    |
| ------------------------- | ----------------------------------------------------------------- | --------------------------------------- |
| `ci_checks.yml`           | On a pull request to `main`, in the merge queue, and on `main`     | Yes, your version                       |
| `copilot-setup-steps.yml` | On a pull request that changes it, and before Copilot's agent     | Yes. Copilot uses `main`'s              |
| `staging_deploy.yml`      | After CI passed on `main`                                          | No. The first run is the merge          |
| `prod_deploy.yml`         | By hand, from `main`                                               | No. The first run is the next promotion |
| `ghcr_cleanup.yml`        | At the end of each staging deploy, or by hand. **Deletes images** | No                                      |
| `update_skills.yml`       | Started by pesu-dev/skills, or after CI on its own branch         | No                                      |

## 2. Names that others depend on

- **`Greenlight - CI checks`** is the check that the ruleset of `main` requires, by this name. If it
  is renamed or does not run, nothing can merge.
- **`CI Checks`** is the name that `staging_deploy.yml` and `update_skills.yml` wait for. Renaming
  it stops both, without an error.
- **A new job counts only when `greenlight` knows it**: in its `needs` **and** in `CHECK_RESULTS`.
- `greenlight` accepts a skipped job, because `pr_source_checker` and `pr_image_build` do not run in
  the merge queue. So a job whose `if:` is wrong passes too: look at the run, not at the colour.
- Keep the `merge_group` trigger. The queue waits for the check on its own branch.
- `build_push_image.yml` and `deploy_render.yml` belong to pesu-dev/actions, and other projects use
  them. A change there is a pull request there.
- A ruleset, a secret, a variable or an environment is a maintainer's to change. If the merge needs
  one, that goes first in the PR's notes.

## 3. Writing it

- The smallest `permissions`, on the job. `contents: read` is the default here.
- Text from an event, a branch name or a title goes through `env:`, quoted in the script.
- `set -euo pipefail` in a block of more than one command. Without it, a failure in the middle
  passes.
- Logic belongs in a script with tests, not in YAML: `.github/scripts/` or `scripts/`, plain Node
  without packages, since it runs before `pnpm install`. Its tests go in `tests/unit/scripts/`.
- A condition that can be false has to say so in the log. A step that silently does nothing is found
  months later.
- `concurrency`: CI cancels an older run of the same branch. A deploy or a merge never does.
- An action's version is the same in every workflow. Node's version is listed in
  `update-dependencies`.
- A comment says why. For something surprising, say what happened without it.

## 4. Prove it

1. `uvx --from actionlint-py actionlint`.
1. Each changed `run:` block in a shell, with invented inputs: the good case, each failure, and an
   empty value.
1. For a check: break the thing it checks, in a commit on your branch, and see it fail. Then remove
   the commit, and link both runs in the PR.
1. For a workflow that runs only from `main`: say "not run" in the PR, what a maintainer should look
   at in its first run, and how to undo it. Do not start it.
1. The version is raised as for any change (`bump-version`).

Then `.github/CONTRIBUTING.md` and the pull request template, if contributors notice it, and a note
that `.agents/pesudev-skills/oauth2/docs/ci-cd.md` needs the change (`update-agent-skills`).
`security-review` before the PR.

## Never

Make a check pass by asking less of it, add a trigger that gives a pull request secrets, print a
secret or a whole environment, or push a workflow change together with something else.
