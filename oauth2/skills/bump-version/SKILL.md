---
name: bump-version
description: Raise the PESU OAuth2 version in package.json once per pull request - patch, minor or major by what an app would notice - and verify it with the script CI runs. Use when preparing any PR to pesu-dev/oauth2.
---

# Raising the version

`Package checks & Typecheck` fails a pull request unless `version` in `package.json` is higher than
on `main`. Promoting to production tags the release `v<version>`.

| Step      | For                                                                                                                      |
| --------- | ------------------------------------------------------------------------------------------------------------------------ |
| **patch** | Fixes, docs, tests, CI, refactors, dependencies, small changes to a page                                                 |
| **minor** | Something new that an app, a developer or a student can use                                                              |
| **major** | Anything in the "Breaks" column of `.agents/pesudev-skills/oauth2/docs/api-contract.md`. A maintainer agreed to it first |

One step per pull request, whatever the number of commits.

```bash
git fetch origin
git show origin/main:package.json | grep '"version"'
pnpm version patch --no-git-tag-version          # or minor, major
node scripts/check_version_bump.mjs
git add package.json && git commit -m "chore: bump version to <version>"
```

`--no-git-tag-version` matters: without it, pnpm also makes a commit and a tag, and tags belong to
releases.

- If your branch was raised already and `main` has not caught up, do nothing.
- If another pull request took your number, start again from `main`'s.
- `pnpm-lock.yaml` does not contain the version, so it does not change.
- A pull request that changes nothing but `.agents/` and `.github/agents/` needs no new version: the
  check lets it through, because none of that is deployed. The automatic skills updates are the case
  it is for.
