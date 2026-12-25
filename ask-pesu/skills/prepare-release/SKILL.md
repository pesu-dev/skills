---
name: prepare-release
description: Help a maintainer deploy ask-pesu to production - list what is on dev but not on main, flag services/db changes, new secrets and contract changes, write the checklist and rollback, and check the Spaces afterwards. Use when a maintainer is about to run Deploy to Production or has just run it. Never starts the deploy.
---

# Preparing a production deploy

A maintainer starts **Deploy to Production**. It fast-forwards `main` to `dev`, then deploys both
services, whatever changed. Deploys are rare, and batch several merges. `dev` being ahead of `main`
is normal: do not suggest a deploy because of it. The exception is a merged fix that only production
can use, such as one in `services/db`. Mention that once.

## 1. What would ship

```bash
git fetch origin
git merge-base --is-ancestor origin/main origin/dev && echo "main can fast-forward"
git log --oneline origin/main..origin/dev
git diff --stat origin/main origin/dev -- services/db conf requirements.txt services/api/conf .env.example
gh run list --repo pesu-dev/ask-pesu --branch dev --limit 10
```

## 2. What to look at

| In the diff                             | Means                                                                                          |
| --------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `services/db/`                          | This code has run nowhere yet. Read it again, and say what to watch                            |
| `conf/collection.yaml`, a changed value | **Stop.** Both services refuse a collection that does not match (`change-collection-contract`) |
| `.env.example`                          | A new variable. It must be set on the Spaces that need it before the deploy                    |
| `requirements.txt`                      | Both images change. The last Docker Container Build on `dev` must be green                     |
| `services/api/conf/config.yaml`         | Answers change. Were they compared in the PR?                                                  |

Every deploy restarts the listener. The catch-up re-reads the last `CATCH_UP_COMMENTS`; comments
older than that, from while it was down, are lost.

## 3. Check `askpesu-dev` first

It runs `dev`'s api. One request each: `/health`, `/docs`, the page, and one real question. A
sleeping Space takes a while to answer.

## 4. Hand over

```markdown
## Ships
- <PR>: <what users will notice>
## Needs attention
- <services/db changes, new variables, dependencies, prompt changes>
## Before
- [ ] <variables set>  - [ ] Docker Container Build green on dev  - [ ] askpesu-dev answers
## After
- [ ] askpesu: /health, the page, one question, its sources
- [ ] askpesu-db: /health is ok, and the log shows the catch-up finishing
## Rollback
Commit now in production: <sha of origin/main>. Steps: docs/ci-cd.md, "Rollback".
```

## 5. Afterwards, if asked

```bash
curl -s https://pesu-dev-askpesu.hf.space/health
curl -s https://pesu-dev-askpesu.hf.space/quota
curl -s https://pesu-dev-askpesu-db.hf.space/health
```

Hugging Face builds the image after the workflow has finished, so the old version can answer for
some minutes. New writes appear when someone comments on r/PESU.

## Never

Run `deploy-prod.yaml`, push to `main` or to a Space, or set variables. The rollback is a
maintainer's too.
