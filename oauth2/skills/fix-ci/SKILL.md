---
name: fix-ci
description: Diagnose and fix a failing GitHub Actions check on a PESU OAuth2 PR or on main - source, version, types, lint, coverage, integration tests, build, image, staging deploy, Update agent skills - by reading the log, reproducing locally and fixing the cause without weakening the check. Use whenever a check is red.
---

# Fixing CI

```bash
gh pr checks <n> --repo pesu-dev/oauth2
gh run view <run-id> --repo pesu-dev/oauth2 --log-failed | head -150
gh run list --repo pesu-dev/oauth2 --branch main --limit 10        # is main red too?
```

Read the first real error, not the last line. `Greenlight - CI checks` only repeats what another job
said. The checks are described in `.agents/pesudev-skills/oauth2/docs/ci-cd.md`.

## By check

| Check                             | Usual causes                                                                        | Fix                                                                            |
| --------------------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `PR source checker`               | A fork, or a head of `main`                                                         | Push the commits to a new branch of `pesu-dev/oauth2` and open a new PR        |
| No checks at all                  | The base is not `main`                                                              | `gh pr edit <n> --base main`, then push again                                  |
| Package checks: version           | Not raised, or another PR took the number                                           | `bump-version`                                                                 |
| Package checks: Copilot agents    | `.github/agents/` differs from the roles                                            | `git submodule update --init`, then `node scripts/sync_agents.mjs`, and commit |
| Package checks: types or lint     | Next.js makes some types while it builds, so a clean checkout can differ from yours | `rm -rf .next next-env.d.ts`, then `pnpm typecheck && pnpm lint`               |
| `Unit tests`                      | A failure, or coverage below 95%. The table names the files                         | A test for the lines that are not covered (`write-tests`)                      |
| Unit tests pass here, not there   | An `.env` value, a certificate in `scratch/`, the time zone, or the order of tests  | `TZ=UTC pnpm test:coverage`, in a clean clone                                  |
| `Integration tests`               | A real race, or a container that did not start                                      | Run the file ten times. If it fails once, it is a bug, not bad luck            |
| `Next.js Production Build`        | Something reads the configuration or the database at module level                   | `pnpm build` in a clean clone, without `.env`                                  |
| `Build image on PR / Build image` | The lockfile, a file that `.dockerignore` leaves out, or a registry that is down    | `docker build -t pesu-oauth2 .`                                                |
| Staging Deploy (after a merge)    | Render refused it, or the service did not come up: often a missing variable         | A maintainer's. Give them the log line and the commit                          |
| Promote Staging to Production     | The tag exists on another commit                                                    | Nothing to release, or a version that was not raised (`prepare-release`)       |
| Update agent skills               | It says why it did not merge                                                        | "Skills updates" in `.agents/pesudev-skills/oauth2/docs/ci-cd.md`              |

If `main` fails in the same way, it is not your PR. Say so, with the run as evidence, and fix it in
a separate PR if asked.

## Then

Fix it on the PR's branch, run the same command locally, and push. For a runner or network failure,
ask for a re-run, or run `gh run rerun <run-id> --repo pesu-dev/oauth2 --failed` once.

## Never

Edit a workflow, a threshold, the ESLint settings or `scripts/check_version_bump.mjs` to get past a
failure, retry a flaky test until it passes, use `--no-verify`, or start a deploy to "see if it
works". If the check itself is wrong, say so and leave it to a maintainer. If they want it changed,
`change-workflow`. After three attempts at
one failure, stop and report the log lines.
