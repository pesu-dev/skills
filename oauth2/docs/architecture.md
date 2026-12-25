# Architecture

One Next.js 16 App Router app, with MongoDB through Mongoose. Pages are React 19 server components
unless they need state. There is no other service: the authorization server, the resource API and
the pages share one process.

## What happens before a route runs

`src/proxy.ts` is what Next.js 16 calls the former middleware. It runs before every request except
static files, in this order:

1. Answers CORS preflights for the public OAuth and resource routes (`OIDC_ROUTES`).
1. Applies the limits per client address to sign-in, token, device start and token exchange.
1. Refuses cross-site writes to `/api/internal/*`.
1. Requires the `pesu_session` cookie for `/portal`, `/admin`, `/settings` and their internal APIs.
   A page redirects to `/login`; an API answers 401.
1. Rewrites `/api/<resource>` to `/api/v1/<resource>`.
1. Adds CORS headers to the public routes and security headers to everything.

It only proves that somebody is signed in. Each route checks the session again, and that the caller
owns the thing or is an admin (`checkAdmin` in the admin routes).

## Signing in to an app (authorization code)

| Step                                 | Where                                                                               |
| ------------------------------------ | ----------------------------------------------------------------------------------- |
| Validate the request                 | `AuthorizePage` in `src/app/oauth2/authorize/page.tsx`                              |
| Derive the mode                      | The same, with `requiresDelegated`                                                  |
| Send a signed-out student to sign in | `/login?return_to=...`, with `mode` added to the URL                                |
| Check the login at PESU Academy      | `POST` in `src/app/api/internal/auth/login/route.ts`, through `AcademyClient.login` |
| Keep the credentials, if delegated   | `pendingCredentialStore`, in memory, for 10 minutes                                 |
| Gates                                | Suspended, then testing: owner and testers only                                     |
| Skip the screen if already granted   | A consent that covers the scopes and the mode                                       |
| Ask the student                      | `src/app/oauth2/authorize/consent-client.tsx`                                       |
| Repeat every check, then write       | `src/app/api/internal/consent/route.ts`: consent, vault and code in one transaction |
| Exchange the code                    | `exchangeAuthorizationCode` in `src/lib/oidc/token-service.ts`                      |
| Make the tokens                      | `issueTokens`, then `mintAccessToken` and `mintIdToken` in `src/lib/oidc/jwt.ts`    |

The device flow (RFC 8628) starts at `/oauth2/device_authorization`, is approved on `/device` with
the same consent component, is written by `src/app/api/internal/device/route.ts`, and ends in
`exchangeDeviceCode`.

## Reading PESU Academy data

`createResourceHandler` (`src/lib/api/resource-route.ts`) → `requireScope` (`src/lib/api/guard.ts`:
token, scope, limit, then user, client and consent as they are now) → `withAcademySession`
(`src/lib/academy/session.ts`: opens the vault, renews the session) → `fetchResource`
(`src/lib/academy/resources.ts`: calls PESU Academy, keeps the listed fields).
`.agents/pesudev-skills/oauth2/docs/academy.md` has the details.

## The two modes

- **Identity**: the password proves who the student is and is then dropped. No `vault` document is
  written.
- **Delegated**: the password and the PESU Academy session are sealed in the `vault` collection,
  because the server has to read data later.

A resource scope always means delegated mode, and the student decides. `mode=delegated` without a
resource scope needs `delegated_allowed` on the client, which only an admin sets.

## The gates

Every path that authorizes a client or issues something for a student checks all that apply:

| Gate                                              | Checked in                                                                        |
| ------------------------------------------------- | --------------------------------------------------------------------------------- |
| The client is suspended                           | Authorize, consent, device approval, `authenticateClientForToken`, `requireScope` |
| The client is testing: owner and `client_testers` | Authorize, consent, device approval                                               |
| The user is deleted (`deleted_at` is set)         | Sign-in, every grant, userinfo, `requireScope`                                    |
| The redirect URI is registered, compared exactly  | Authorize and consent, and against the code in the exchange                       |
| Consent still holds for this scope                | `requireScope` on each call                                                       |

A new path needs the same list. `getAcademySession` is not a gate: it looks for the user only when
it renews the session, so its caller has to have checked.

## The life of an app

| `publishing_status`  | Who can sign in to it                         | How it gets there                                                                      |
| -------------------- | --------------------------------------------- | -------------------------------------------------------------------------------------- |
| `testing`            | The owner and the testers                     | Every new app. A rejected request. An admin reinstates it, unless they pick production |
| `pending_production` | The same                                      | The owner asks for production, with a justification                                    |
| `production`         | Every student                                 | An admin approves the request, or reinstates it to this                                |
| `suspended`          | Nobody. New tokens and data calls are refused | An admin suspends it, with a reason                                                    |

- An owner can never move an app to production, and `delegated_allowed` is set only by the admin's
  decision on a request: a rejection clears it, a suspension leaves it.
- The owner decides about the redirect URIs, the testers, the secret and the device flow.
- Each decision sends the owner a mail.
- A new state, or a new way into one, has to be added to every gate above, to the portal and to the
  admin page.

## State that lives in the process

The rate limiters, the credentials waiting for consent, a signing key generated when none is
configured, and the open database connection. So **the app runs as a single instance**. A restart
forgets them: a student in the middle of a delegated sign-in has to sign in again. Do not add
in-process state that must survive a restart or be shared.

## Easy to get wrong

- **Connect before you query.** A query that runs before `connectToDatabase()` waits ten seconds and
  then fails. Every handler calls it first.
- **`getConfig()` reads the environment each time, and throws outside `local` when a secret is
  missing.** Call it inside a request. At module level it runs during `pnpm build`, which has no
  secrets.
- **The issuer comes from the configuration**, never from the request's `Host`.
- **Never read `x-user-sub` or `x-user-name`.** The proxy sets them for signed-in requests, nothing
  uses them, and a value the caller sent is not removed. Verify the cookie with
  `verifySessionToken`.
- **Unknown scopes are dropped, not refused** (`parseScopes`). Without `openid` the request fails.
- **Errors of the authorize page are shown on it**, not sent to the redirect URI. Only a denied
  consent goes back to the app, as `access_denied`.
- **Sign-in keeps the password only if it knows the flow is delegated**: from `mode=delegated` in
  `return_to`, from the client's `delegated_allowed`, or from a device code's scopes. That is why
  the authorize page adds `mode` before it redirects.
- **`params`, `searchParams` and `cookies()` are promises** in this version of Next.js.
- **A changed Mongoose schema needs a restart of `pnpm dev`**: models are cached across reloads.
- **A new resource name goes in `RESOURCE_ENDPOINTS`** in `src/proxy.ts`. Without it the route works
  but has no CORS headers and no `/api/<resource>` alias.
