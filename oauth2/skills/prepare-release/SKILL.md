---
name: prepare-release
description: Help a maintainer promote PESU OAuth2 from staging to production - list what would ship, flag new variables, stored data, contract and dependency changes, write the checklist and rollback, and check production afterwards. Use when a maintainer is about to run Promote Staging to Production or has just run it. Never starts or approves it.
---

# Preparing a promotion to production

A maintainer starts **Promote Staging to Production** (`prod_deploy.yml`) from `main` and approves
it. It deploys the image that `main` built, so staging already runs exactly what would ship.

## 1. What would ship

```bash
git fetch origin --tags
last=$(gh release view --repo pesu-dev/oauth2 --json tagName --jq .tagName)
git log --oneline "$last"..origin/main
git diff --stat "$last" origin/main -- src/lib/config.ts .env.example src/lib/db src/lib/oidc package.json Dockerfile
git show origin/main:package.json | grep '"version"'
gh run list --repo pesu-dev/oauth2 --branch main --limit 6
```

If the only changes are in `.agents/` and `.github/agents/`, there is nothing to release, and the
workflow stops because the tag exists.

## 2. What to look at

| In the diff                        | Means                                                                                           |
| ---------------------------------- | ----------------------------------------------------------------------------------------------- |
| `src/lib/config.ts`                | A new required variable. **Set it on the production service first**, or every request fails     |
| `src/lib/db/models/`               | New indexes are created when it starts. Changed ones are not. Is there something to do by hand? |
| `src/lib/oidc/`, `src/app/oauth2/` | Does an app notice? Then the version is a major one, and developers have been told              |
| `src/lib/crypto/`                  | Can it still open what production stored? Do old client secrets still work?                     |
| `src/lib/academy/`                 | Has somebody signed in on staging since?                                                        |
| `package.json`, `Dockerfile`       | Is the memory use on staging what it was?                                                       |

The deploy restarts the server. Students who are between sign-in and consent start again, and limits
start from zero.

## 3. Check staging first

```bash
curl -s https://pesu-oauth2-staging.onrender.com/health
curl -s https://pesu-oauth2-staging.onrender.com/.well-known/openid-configuration
curl -s https://pesu-oauth2-staging.onrender.com/jwks.json
```

`/health` says only that the process runs. Discovery reads the configuration, so it fails when a
variable is missing. Ask the maintainer to sign in to one app there: only a person can do that.

## 4. Hand over

```markdown
## Ships v<version>
- <PR>: <what students or developers will notice>
## Needs attention
- <new variables, stored data, contract, dependencies>
## Before
- [ ] <variables set on production>
- [ ] CI and Staging Deploy green on this commit
- [ ] Signed in to an app on staging, with a delegated consent if that changed
## After
- [ ] /health, discovery and /jwks.json on production: the same `kid` as before
- [ ] Signed in to one app
- [ ] The release and its notes exist
## Rollback
In production now: <tag and commit>. If the deploy fails, the workflow puts that image back itself.
If a problem shows later: revert on `main`, raise the version, and promote again.
```

A rollback does not undo what the new version stored. Say what the old version does with it.

## 5. Afterwards, if asked

The same three requests to `https://pesu-oauth2.onrender.com`, and
`gh release view --repo pesu-dev/oauth2`.

## Never

Start or approve the workflow, retag an image, create a tag or release, or set a variable. The
rollback is a maintainer's too.
