---
name: rotate-secret
description: Plan the replacement of a PESU OAuth2 secret or key, knowing what stops working - an app's client secret, SESSION_SECRET, the vault key, the signing key, the token exchange secret, the MongoDB certificate, the mail password. Use when one was committed, pasted, logged or may have been seen, or is due for replacement. Never handles a real value, Render or Atlas.
---

# Replacing a secret

A maintainer replaces secrets. You find out what is affected and write the steps. Never ask for a
value, repeat one, or put one in a command.

## 1. If it has leaked

1. Tell the human at once and privately: which secret, where it was seen, since when, and who could
   see it. No issue, pull request or commit message about it.
1. Treat it as known, however short it was visible. Deleting the message or rewriting the history
   does not help: `pesu-dev/oauth2` is public, and GitHub keeps old commits reachable.
1. Replace first. Find out how it happened afterwards.
1. Staging and production should have different values. Ask whether they do. If not, replace both.

## 2. What each one does

All but the first are environment variables on Render. A new value needs a restart, so sign-ins in
progress are lost.

| Secret                                    | Stops working                                                       | Goes on                                      | With it                                                    |
| ----------------------------------------- | ------------------------------------------------------------------- | -------------------------------------------- | ---------------------------------------------------------- |
| An app's client secret                    | The old secret, at once                                             | The app's tokens                             | Its owner does it: "Rotate Secret" on the app's page       |
| `SESSION_SECRET`                          | Everybody's session on our pages                                    | The apps' tokens                             | Look at what admins and owners changed while it was known  |
| `VAULT_MASTER_KEY`                        | Reading PESU Academy data, for every student                        | Sign-in, tokens and consents                 | **Empty the `vault` collection too** (below)               |
| `TOKEN_SIGNING_KEY_PEM`                   | Every access and ID token                                           | Refresh tokens: apps get new tokens for them | **A new `TOKEN_SIGNING_KEY_ID` at the same time** (below)  |
| `TOKEN_EXCHANGE_SECRET`                   | The first-party client, until it has the new one                    | Everything else                              | Change it in both places                                   |
| The certificate in `MONGO_X509_CERT_PATH` | Everything, if the old one is withdrawn before the new one is in    | Everything, if the new one goes in first     | A new one in Atlas, then on Render, then withdraw the old  |
| `GMAIL_SMTP_APP_PASSWORD`                 | Mails. No action waits for one                                      | Everything else                              | Withdraw the old one in the Google account                 |

**The vault key.** `getAcademySession` cannot open old documents any more, and data calls answer 403
`consent_required`. The app then sends the student here again. But the authorize page only looks
whether a `vault` document exists: a student who is still signed in gets a new code without typing
the password, and the next data call fails in the same way. With the collection empty, the page asks
for the password, and the credentials are sealed with the new key.

If somebody had both the old key and the database, they have the passwords. Only the students can
change those, at PESU Academy, so they have to be told.

**The signing key.** With a new key id, an app's library sees an id it does not know, fetches
`/jwks.json` again and goes on. With the old id, it finds the old key in its memory and refuses
every new token until it happens to fetch the keys again. Access tokens signed with the old key get
a 401 here at once. After a leak that is the point. Without one, publish both keys for a while
first, which is not built (`change-oidc-flow`).

## 3. Try it here

Before a plan for the vault or the signing key, run it against a local MongoDB with invented values
(`run-locally`): sign in with the old value, restart the server with the new one, and try the token,
the refresh and the data call again.

## 4. Hand over the plan

```markdown
## Replace <secret> on <environment>
Why, and since when it was known.
## Steps, in order
1. <what, and where>
## What people notice
<apps, students, admins: for how long, and what they do>
## Check
- `/health`, discovery, and the new key id in `/jwks.json`
- one sign-in by the maintainer, and one data call
## Undo
<or: cannot be undone>
```

If the way it leaked can happen again, propose the fix as a change of its own, worded without the
incident.

## Never

Read a secret from a machine, a log or a dashboard to "check" it, test whether a leaked one still
works, change a variable, or connect to Atlas.
