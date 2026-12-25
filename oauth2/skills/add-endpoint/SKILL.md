---
name: add-endpoint
description: Add or change a PESU OAuth2 route that is not a PESU Academy resource - for the developer portal, admin review, student settings, or a public protocol endpoint - with its session check, ownership, limits, errors, mail and docs. Use whenever a route is added or its input or output changes.
---

# Adding or changing a route

For student data under `/api/v1`, use `add-resource-endpoint`. For OAuth endpoints, also
`change-oidc-flow`.

## 1. Where it goes

| It is for                        | Path                         | Protected by                                             |
| -------------------------------- | ---------------------------- | -------------------------------------------------------- |
| A signed-in developer            | `/api/internal/portal/...`   | Proxy: session, origin. Route: owns the app              |
| An admin                         | `/api/internal/admin/...`    | Proxy: session, origin. Route: `checkAdmin`              |
| A signed-in student's own things | `/api/internal/settings`     | Proxy: session, origin. Route: only their own `sub`      |
| Apps, publicly                   | `/oauth2/...`, `/api/v1/...` | The route itself, and CORS and a limit in `src/proxy.ts` |

A path outside `PROTECTED_API_PREFIXES` gets **no** session check from the proxy. `consent` and
`device` are such paths, and check for themselves.

## 2. The order inside

1. Verify the session or token, even behind the proxy: `verifySessionToken` on the `pesu_session`
   cookie, then 401.
1. Read the body and check types, lengths and allowed values, by hand like its neighbours. A string
   that goes into a query must be checked to be a string.
1. `await connectToDatabase()`.
1. Find the thing **and** the right to it in one query:
   `{ client_id: clientId, owner_sub: session.sub }`. Not found and not yours are both 404.
1. Check the state it has to be in, in the filter of the update, so that two requests cannot both
   pass (`change-data-model`).
1. Write, in one transaction if more than one collection changes.
1. Tell people what changed: `notifySubQuietly` for anything a student or an owner would want to
   know, such as access given, access ended or a secret replaced. Not awaited, and after the
   transaction.
1. Answer with the fields the page needs, by name. Never a whole document.

`src/app/api/internal/portal/clients/[clientId]/rotate-secret/route.ts` is a short one to copy from.

- Route `params` are a promise: `const { clientId } = await params;`.
- Errors of `/api/internal` are `{ error: '<sentence for a person>' }`. Public ones use `error` and
  `error_description`.
- 400 bad input, 401 not signed in, 403 signed in but not allowed, 404 not found or not yours, 409
  somebody was faster, 429 too many.

## 3. If it is public

- `OIDC_ROUTES` in `src/proxy.ts` for CORS, and a limiter from `src/lib/rate-limit.ts` with a key
  that cannot mix callers.
- `src/app/docs/docs-data.ts`, `createEndpoints`. Discovery, if the standard has a name for it.
- `Cache-Control: no-store` if it returns a token or data about a student.

## 4. Prove it

- Unit tests that call the handler: no session, somebody else's thing, bad input, each state it
  refuses, success. Assert what was written, not only the status.
- `tests/unit/proxy.test.ts`, if the proxy changed.
- Integration, for a transaction, two requests at once, or access that must end.
- Once with `curl` against a local server, with and without the cookie (`run-locally`).
