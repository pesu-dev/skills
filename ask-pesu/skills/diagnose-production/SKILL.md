---
name: diagnose-production
description: Find out why an ask-pesu Space misbehaves - no answers, "quota" or timeout errors, wrong answers, a Space that will not start, or new threads missing - from /health, /quota, logs and recent deploys, without restarting anything or spending credits. Use for any report about askpesu, askpesu-dev or askpesu-db.
---

# Diagnosing a Space

| Space         | Runs                  | Collection      | Address                                 |
| ------------- | --------------------- | --------------- | --------------------------------------- |
| `askpesu`     | api, from `main`      | `ask-pesu-prod` | `https://pesu-dev-askpesu.hf.space`     |
| `askpesu-dev` | api, from `dev`       | `ask-pesu-prod` | `https://pesu-dev-askpesu-dev.hf.space` |
| `askpesu-db`  | listener, from `main` | `ask-pesu-prod` | `https://pesu-dev-askpesu-db.hf.space`  |

## 1. Look, once

```bash
curl -s -m 60 -w '\n%{http_code}\n' https://pesu-dev-askpesu.hf.space/health
curl -s -m 60 https://pesu-dev-askpesu.hf.space/quota
curl -s -m 60 -w '\n%{http_code}\n' https://pesu-dev-askpesu-db.hf.space/health
curl -s https://huggingface.co/api/spaces/pesu-dev/askpesu/runtime          # its stage and hardware
gh run list --repo pesu-dev/ask-pesu --workflow deploy-prod.yaml --limit 3
gh run list --repo pesu-dev/ask-pesu --workflow deploy-dev-api.yaml --limit 3
```

A Space that has been asleep needs time to start, so try once more before you call it down. The logs
are on the Space's page, for people with access: ask for the lines you need. They contain users'
questions, so do not quote those.

## 2. Match the symptom

| Symptom                                                       | Likely cause                                                                                      | Next                                                             |
| ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| `/ask` answers 429, `/quota` has `next_available`             | A cooldown: about a day after a rate limit, or until credits renew                                | Wait, or a maintainer adds credits and restarts, which clears it |
| An `error` event about credits, while `/quota` says available | The first refusal: the cooldown starts with it                                                    | The same                                                         |
| `error`: "took longer than ..."                               | A slow provider, or requests queueing for the reranker                                            | The provider's status; compare with `askpesu-dev`                |
| `error`: "spent its whole answer budget"                      | Thinking mode ran out of `max_new_tokens`                                                         | `change-prompts` if it is common                                 |
| The Space does not start                                      | A startup check refused: the last log line names the value                                        | `docs/failure-handling.md`; a variable is a maintainer's to set  |
| Build error                                                   | Dependencies or the Dockerfile                                                                    | `fix-ci`, and Docker Container Build on `dev`                    |
| `/` answers 503                                               | The image has no frontend build                                                                   | The first stage of the build log                                 |
| A blank page after a deploy                                   | A cached page that names old files                                                                | Check that `/` still sends `Cache-Control: no-cache`             |
| "I don't have that information", to everything                | Nothing clears the cutoff: a bad `rag.*` value, or an empty or wrong collection                   | The commits in the last deploy; `trace.py` in `compare-answers`  |
| One wrong answer                                              | Not an incident                                                                                   | `compare-answers`                                                |
| db `/health` is 503, "payload"                                | A contract violation. The listener has stopped for good                                           | `fix-bug`, then a production deploy                              |
| db `/health` is 503, "consecutive writes"                     | The Qdrant key, URL or cluster                                                                    | A maintainer checks the cluster                                  |
| db `/health` is ok, but new threads are missing               | Reddit errors in the log, a comment AutoModerator wrote, or a gap longer than the catch-up covers | The log; only a backfill fills an old gap                        |

api `/health` says only that the process is up. It checks neither Qdrant nor the provider.

## 3. Reproduce

Locally, with the same commit (`main` for `askpesu`), a read-only key and the reported question
(`run-locally`). Send a live Space one question at most, and only if nothing else can answer: each
one spends the credits that visitors use.

## 4. Report

Since when, what you saw (with times), which commit is deployed, the cause and how sure you are, and
the next step: a fix, a revert on `dev`, a rollback (`docs/ci-cd.md`), a variable to set, or waiting
until a stated time. A maintainer does everything that touches a Space.
