---
name: update-dependencies
description: Add, upgrade or remove a PESU OAuth2 dependency - npm packages with pnpm, Next.js and React, Node, pnpm, the base image, MongoDB's version and GitHub Actions - keeping the lockfile honest and proving that the image still builds and signs in. Use for any version change or new package.
---

# Updating dependencies

**A new package needs the human's agreement** unless the issue asks for it. This server holds
passwords, and every package runs with full access to them. First look for the function in Node, in
Next.js and in what is installed.

## Before adding one

Who maintains it, when it was last released, its licence (the project is MIT), how many packages it
brings along (`pnpm why <name>`), and whether it runs something at install. Put the answers in the
PR.

## Packages

```bash
pnpm add <name>                      # or: pnpm add -D <name>, for tests and tools
pnpm update <name>                   # within the range in package.json
pnpm add <name>@<version>            # beyond it
pnpm remove <name>
pnpm install --frozen-lockfile       # what CI runs
git diff --stat pnpm-lock.yaml       # only what you meant to change
```

- Only pnpm, never npm or yarn. Commit `package.json` and `pnpm-lock.yaml` together, and never edit
  the lockfile by hand. After a conflict, take `main`'s and run the command again.
- pnpm runs no package's install script, unless it is listed as `onlyBuiltDependencies` in
  `pnpm-workspace.yaml`. None is. Adding one is a security decision: say why.
- One upgrade per pull request, unless packages belong together: `next` with `eslint-config-next`,
  `react` with `react-dom` and their types, `vitest` with `@vitest/coverage-v8`, `testcontainers`
  with `@testcontainers/mongodb`.

## Read the changelog of these

| Package                 | Check                                                                                 |
| ----------------------- | ------------------------------------------------------------------------------------- |
| `next`, `react`         | `src/proxy.ts` still runs, `cookies()` and `params`, the standalone output, the build |
| `jose`                  | Key import, `kid`, algorithms. Tokens made by the old version must still verify       |
| `mongoose`              | Transactions, defaults, index creation. The integration tests                         |
| `@node-rs/argon2`       | Hashes made by the old version must still verify. It has native code: build the image |
| `axios`, `tough-cookie` | How forms, headers and cookies are sent to PESU Academy                               |
| `zod`                   | `src/lib/config.ts`                                                                   |
| `tailwindcss`           | Look at every page: a changed default is not visible in a test                        |

## Versions of tools

- **Node** is in `Dockerfile`, every job of `.github/workflows/ci_checks.yml`,
  `.github/workflows/copilot-setup-steps.yml` and `.github/CONTRIBUTING.md`. `@types/node` is
  still on 22: raise it in the same pull request.
- **pnpm** is `packageManager` in `package.json`.
- **MongoDB** is `mongo:7` in `docker-compose.yml`, `tests/integration/setup.ts` and CI. All three
  change together, and only when the clusters do.
- **Actions** in workflows are pinned to a version. Changing one is a change to CI:
  `change-workflow`.
- `.agents/pesudev-skills` updates itself (`.agents/pesudev-skills/oauth2/docs/ci-cd.md`).

## Verify

1. `run-checks`, including the image: `docker build -t pesu-oauth2 .`
1. `pnpm audit --prod`. Report what the change adds or removes, and list what `main` has too
   separately.
1. `run-locally`'s script for `code` and `device`.
1. The pages, for `next`, `react`, `tailwindcss` or `next-themes` (`test-in-browser`).
1. In the PR: what changed and why, what the changelog says about breaking changes, and what was not
   run.
