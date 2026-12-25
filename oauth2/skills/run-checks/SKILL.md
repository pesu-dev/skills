---
name: run-checks
description: Run every check PESU OAuth2's CI runs on a pull request, side by side, plus the ones it does not run (the image started, workflows, dependency audit), and report the results truthfully. Use before committing, before a PR, and to verify someone else's branch.
---

# Running the checks

## What CI requires

Run them side by side, as far as the machine has the memory. Only the type check and the build do
not go together (see below):

```bash
pnpm typecheck
pnpm lint
pnpm test:coverage                          # unit tests; fails below 95%
pnpm test:integration                       # needs Docker; one container per file
pnpm build
node scripts/check_version_bump.mjs         # last, once the version is raised
node scripts/sync_agents.mjs --check        # needs the submodule
```

CI also builds the Docker image: `docker build -t pesu-oauth2 .`. Do it when you change
dependencies, the `Dockerfile`, `next.config.ts`, or where files live.

While you work, one file at a time is faster: `pnpm test:unit <file>`,
`pnpm test:integration <file>`. That does not replace the full run at the end.

## What CI does not run

| You changed                | Also run                                                                                            |
| -------------------------- | --------------------------------------------------------------------------------------------------- |
| A flow, a route, the proxy | `run-locally`: its script, and your own path                                                        |
| A page                     | `test-in-browser`                                                                                   |
| Dependencies, `Dockerfile` | Start the built image and ask for `/health` and discovery (`run-locally`). `pnpm audit --prod`      |
| A workflow                 | `uvx --from actionlint-py actionlint`, and each changed `run:` block in a shell with made-up inputs |
| A script in `scripts/`     | The script, with good and bad input                                                                 |

## Reading the result

- `pnpm build` needs no environment variable. If yours fails for a missing one, something reads the
  configuration while it is loaded (`.agents/pesudev-skills/oauth2/docs/architecture.md`).
- Coverage is measured over the whole suite. Look at the lines of your files in the table, not only
  at the total.
- `actionlint` does not know `client-id` and `queue` in `.github/workflows/update_skills.yml` yet.
  Those messages are not problems.
- An integration test that times out while starting its container is Docker, not the code. Run that
  file alone, and say so.
- `pnpm typecheck` reads types that `pnpm build` writes under `.next`, so run those two one after
  the other. If it complains about a file there, delete `.next` and run it again.

## Report

Each command with its result and counts, then **Not run** with the reasons. A check that fails on
`main` too is reported as such, with the evidence, not left out.
