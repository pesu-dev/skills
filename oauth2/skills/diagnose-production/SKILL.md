---
name: diagnose-production
description: Find out why PESU OAuth2 misbehaves on staging or production - sign-in fails, every app is refused, data calls answer 401, 403 or 502, everybody signed out, a failed deploy - from public endpoints, recent deploys and logs a human provides, without touching data or restarting anything. Use for any report about a deployed server.
---

# Diagnosing a deployed server

| Environment | Address                                    | Runs                                      |
| ----------- | ------------------------------------------ | ----------------------------------------- |
| Production  | `https://pesu-oauth2.onrender.com`         | The last promoted commit: the release tag |
| Staging     | `https://pesu-oauth2-staging.onrender.com` | The last commit on `main` that passed CI  |

## 1. Look, once

```bash
base=https://pesu-oauth2.onrender.com
curl -s -m 60 -w '\n%{http_code} %{time_total}s\n' $base/health
curl -s -m 60 -w '\n%{http_code}\n' $base/.well-known/openid-configuration
curl -s -m 60 $base/jwks.json
gh run list --repo pesu-dev/oauth2 --workflow prod_deploy.yml --limit 3
gh run list --repo pesu-dev/oauth2 --workflow staging_deploy.yml --limit 3
```

A slow first answer can be a service that was asleep: try once more. `/health` says only that the
process runs. Discovery also reads the configuration.

You cannot see Render's logs or the database. Ask the human for the log lines around a given time,
or for one named field of one document, and to leave out names, tokens and secrets.

## 2. Match the symptom

Only one app fails, and others work? Then it is most likely that app: `connect-app`, whose table has
the errors a single app runs into.

| Symptom                                             | Likely cause                                                                          | Next                                                                                                                                      |
| --------------------------------------------------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `/health` is ok, everything else is a 500           | A required variable is missing. The log names it: `[Config] Missing required secrets` | A maintainer sets it                                                                                                                      |
| Nobody can sign in                                  | PESU Academy is down or has changed. pesu-dev/auth would show it too                  | Look at `https://www.pesuacademy.com`; then `change-academy-client`, or wait                                                              |
| One person cannot sign in                           | Wrong password, not a student's account, or ten tries in a minute                     | The message on the page says which                                                                                                        |
| "Session expired or credentials missing" at consent | More than 10 minutes between sign-in and consent, or a deploy in between              | Sign in again. Often? Compare the times with the deploys                                                                                  |
| Every app says that the signature is wrong          | The signing key changed and its `kid` did not                                         | Compare `/jwks.json` with before, then `rotate-secret`. Without a configured key, each restart makes a new one, which only `local` allows |
| Everybody was signed out here                       | `SESSION_SECRET` changed. Sessions also end after 30 minutes anyway                   | A maintainer                                                                                                                              |
| Data calls: 403 `consent_required` for everybody    | `VAULT_MASTER_KEY` changed, and the old documents are still there                     | `rotate-secret`                                                                                                                           |
| Data calls: 502 for one student                     | The student changed the password at PESU Academy                                      | They update it in settings, or sign in again                                                                                              |
| Data calls: 502 for everybody                       | PESU Academy is down, or changed a `menuId`                                           | `change-academy-client`. `ACADEMY_MENU_IDS` can fix a `menuId` without a release                                                          |
| 429                                                 | A limit. A whole campus can share one address                                         | How many, over what time?                                                                                                                 |
| Mails do not arrive                                 | The mail settings, or Gmail's limit. Sending never blocks an action                   | The log has the error                                                                                                                     |
| The deploy failed                                   | The last step of the run                                                              | `fix-ci`                                                                                                                                  |

## 3. Reproduce

Locally, on the deployed commit (`git switch --detach <tag>`), with `run-locally` and invented data.
Do not try things out on the live server, and do not sign in there.

## 4. Report

Since when, what you saw with times, which commit is deployed, the cause and how sure you are, and
the next step: a fix, a revert, a variable to set, or waiting. A maintainer does everything that
touches a server or its data. If it looks like an attack or a leak, say that first, and only to the
human (`rotate-secret`).
