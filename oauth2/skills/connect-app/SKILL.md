---
name: connect-app
description: Help an app sign students in with PESU OAuth2 - register it, choose the flow and scopes, write or check its side of the code, and find out why its sign-in, refresh or data calls fail. Use for a question or complaint from an app developer, for sample code, and to try the server with a real OpenID Connect library.
---

# Connecting an app

If every app fails, it is the server: `diagnose-production`. This skill is for one app.

## 1. Register it

- In the portal of the server the app will use. Staging and production have separate databases, so
  an app, its secret and its testers exist on one of them only. On your machine,
  `scripts/seed_client.mjs` (`run-locally`).
- A new app is in testing: only its owner and its testers can sign in. A tester has to have signed
  in to that server once before the owner can add them.
- "Request Production" on the app's page opens it to every student once an admin agrees. "The life
  of an app" in `.agents/pesudev-skills/oauth2/docs/architecture.md` has the rest.

| The app                            | Flow                                                                                      |
| ---------------------------------- | ----------------------------------------------------------------------------------------- |
| Has a server                       | Authorization code with PKCE. The secret stays on the server                              |
| A CLI, a device, or a bot          | Device flow: the owner turns it on for the app                                            |
| Runs only in a browser or a phone  | Not without a small server. The portal gives every app a secret, and this one cannot hide it |

A CLI that is given to other people cannot hide a secret either. Say so, and leave it to a
maintainer.

## 2. What its code has to do

- **Use a library, and discovery.** The issuer is the only address to configure. No library is
  tested in CI. `openid-client` 6.9 was tried with this server, with the secret in the header and in
  the body.
- Send `openid`, an `S256` challenge, `state` and `nonce`, and check that the last two come back
  unchanged: `state` with the code, `nonce` in the ID token.
- Ask for the scopes it uses, all of them **each time**: a new consent replaces the old one, so
  asking only for an extra scope takes the others away. An unknown scope is dropped without an
  error, so compare `scope` in the token answer with what was asked.
- **A PESU Academy data scope makes the student hand over the password for storage.** An app that
  only needs to know who somebody is does not ask for one.
- Know the student by `sub`. PRN, SRN and email are data, and come only with their scope.
- Exchange the code once, on the server.
- Save each new refresh token before using it, and refresh from one place at a time. Using an old
  one again ends them all. 14 days after the sign-in, the student signs in again.
- Treat a 401 as "refresh once, then sign in again", a 403 `consent_required` as "sign in again",
  and wait as long as `Retry-After` says after a 429.
- In the device flow, wait `interval` seconds between polls, and 5 more after each `slow_down`.

## 3. When it fails

Ask for the exact request and our exact answer, without the secret, the code and the tokens. Most
errors name the problem.

| The app or the student sees               | Cause                                                                                      | What the developer does                                                          |
| ----------------------------------------- | ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| "Application in Testing Mode"             | The student is neither the owner nor a tester                                              | Adds a tester, or asks for production                                            |
| "Application Suspended"                   | An admin suspended it. The owner got a mail with the reason                                | Asks the admins                                                                  |
| "Client application not found"            | A wrong `client_id`, or the app is on the other server                                     | Compares the server and the id                                                   |
| "Redirect URI is not registered"          | It is compared character by character                                                      | Compares it, including the slash at the end                                      |
| `invalid_client`                          | A wrong or replaced secret, no secret, or a suspended app. `error_description` says which  | Checks the portal                                                                |
| `invalid_grant` for a code                | Used twice, older than 10 minutes, another redirect URI, or a verifier that does not match | Often the app sends the exchange twice                                           |
| `invalid_grant` for a refresh token       | Past 14 days, revoked, or an old one was used again                                        | Saves each new one, and refreshes from one place                                 |
| No refresh token                          | `offline_access` was not asked for                                                         | Adds it                                                                          |
| `unauthorized_client` in the device flow  | It is not turned on for this app                                                           | Turns it on in the portal                                                        |
| 401 "Consent for this scope was revoked"  | The student withdrew it, or consented again to fewer scopes                                | Asks for all scopes again                                                        |
| 403 `consent_required`                    | No usable stored credentials                                                               | Sends the student through sign-in again                                          |
| 403 `insufficient_scope`                  | The token was made without that scope                                                      | Asks for it, and uses the new token                                              |
| 501                                       | The resource is `pending`                                                                  | Nothing. It is not available yet                                                 |
| The ID token's signature is wrong         | The app keeps old keys                                                                     | Fetches `/jwks.json` again. All apps at once: `diagnose-production`              |

## 4. Try it with a real library

`app.mjs` next to this file is a small app that uses `openid-client`. Run it outside the repository,
so that the package does not end up in ours:

```bash
dir=$(mktemp -d) && cp .agents/skills/connect-app/scripts/app.mjs "$dir" && cd "$dir"
pnpm add openid-client
ISSUER=http://localhost:3000 CLIENT_ID=cli_... CLIENT_SECRET=sec_... node app.mjs
```

The values come from `scripts/seed_client.mjs`. Open the address it prints, signed in as the student
of `run-locally`. It shows the claims, and whether userinfo and a refresh worked.

## 5. Then

The answer goes to the human, not to the developer: you do not write to people. If the server was
wrong, `fix-bug`. If the developer could not have known, improve the message or `/docs`
(`update-docs`): the next one has the same question.

Never loosen a check so that one app works, and never ask a developer for a secret or a token.
