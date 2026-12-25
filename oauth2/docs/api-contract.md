# The contract with apps

Other people's apps, CLIs and libraries depend on what this file lists. `/docs`
(`src/app/docs/docs-data.ts`) is the public version, and discovery is the machine-readable one. Keep
the code, both of those and the spec the same.

## Public routes

| Route                               | Method   | Caller proves itself with                                 |
| ----------------------------------- | -------- | --------------------------------------------------------- |
| `/.well-known/openid-configuration` | GET      | Nothing                                                   |
| `/jwks.json`                        | GET      | Nothing                                                   |
| `/oauth2/authorize`                 | GET      | A registered `client_id` and redirect URI. It is a page   |
| `/oauth2/token`                     | POST     | Client secret (Basic or body), or none for public clients |
| `/oauth2/device_authorization`      | POST     | The same, and the device flow turned on for the client    |
| `/oauth2/revoke`                    | POST     | The same as the token endpoint                            |
| `/api/v1/userinfo`                  | GET/POST | An access token                                           |
| `/api/v1/<resource>`                | GET      | An access token with that resource's scope                |
| `/health`                           | GET      | Nothing                                                   |

Every app made in the portal has a secret (`client_secret_post`; the header works too). The server
accepts clients without one, but the portal cannot make them.

`/api/<resource>` is the same as `/api/v1/<resource>`. The public routes answer any origin (CORS
`*`).

Not public: `/oauth2/token-exchange` is for the first-party API client only, and `/api/internal/*`
serves our own pages and may change at any time. Neither is documented for apps.

## Rules of the flows

- `response_type=code` only, PKCE with `S256` for every client, confidential ones too, and `openid`
  in every request.
- Redirect URIs match exactly. They are HTTPS, or HTTP on `localhost` or `127.0.0.1`.
- `mode` is ours, not OAuth's: `identity` or `delegated`, derived from the scopes when left out.
- Grants: `authorization_code`, `refresh_token`, and the device code grant for clients that turned
  it on.
- `/oauth2/revoke` answers 200 whether or not the token existed. It ends a refresh token. **Access
  tokens cannot be revoked**: they last their hour. `/api/v1/<resource>` checks consent on each
  call, so withdrawing it works there at once; `/api/v1/userinfo` checks only the token and that the
  user exists.

## Tokens and lifetimes

| Thing         | Form                                             | Lives                                                                        |
| ------------- | ------------------------------------------------ | ---------------------------------------------------------------------------- |
| Access token  | JWT, RS256, `aud` and `client_id` are the client | 1 hour                                                                       |
| ID token      | JWT, RS256, with `at_hash`, and `nonce` if sent  | 1 hour. Issued with `openid`                                                 |
| Refresh token | `rt_...`, opaque, only with `offline_access`     | 14 days from the first sign-in. Each use replaces it, and keeps the end date |
| Code          | `code_...`                                       | 10 minutes, one use                                                          |
| Device code   | `dev_...`, and `XXXX-XXXX` for the student       | 10 minutes, one use                                                          |

Using an old refresh token again ends every refresh token of that sign-in. `sub` is `usr_...`, stays
the same for a student across apps, and is never given to someone else.

Claims come from the scopes (`profileClaims`), the same in the ID token and in userinfo.
`src/lib/oidc/scopes.ts` lists every scope, what it releases and the words on the consent screen.

## Error shapes

| Where                      | Body                                                                                             |
| -------------------------- | ------------------------------------------------------------------------------------------------ |
| OAuth routes and resources | `{ "error": "<code>", "error_description": "<sentence>" }`, with the RFC's code where it has one |
| `/api/internal/*`          | `{ "error": "<sentence>" }`: the pages show it to the student as it is                           |
| `/oauth2/authorize`        | A page with the message                                                                          |

Token errors are `invalid_request`, `invalid_client` (401), `invalid_grant`, `unauthorized_client`,
`unsupported_grant_type`, and for devices `authorization_pending`, `slow_down`, `access_denied` and
`expired_token`. Too many requests is a 429 with `temporarily_unavailable` and `Retry-After: 60`.

The resource API's statuses:

| Status | `error`                   | When                                                                  |
| ------ | ------------------------- | --------------------------------------------------------------------- |
| 400    | `invalid_request`         | An unknown, missing or malformed query parameter                      |
| 401    | `invalid_token`           | A bad token, a deleted user, a suspended client, or consent withdrawn |
| 403    | `insufficient_scope`      | The token lacks the scope                                             |
| 403    | `consent_required`        | No usable stored credentials: the student has to authorize again      |
| 429    | `rate_limited`            | More than 30 calls a minute for one student and app                   |
| 501    | `resource_unavailable`    | The resource was never seen returning data                            |
| 502    | `academy_unavailable`     | PESU Academy failed or refused                                        |
| 503    | `temporarily_unavailable` | The server lacks its vault key                                        |

A success is `{ "resource": "<name>", "data": [ ... ], "fetched_at": "<UTC>" }`. A value PESU
Academy does not have is left out of its row, never sent as null or zero.

## Dates

- An instant is ISO 8601 in UTC (`fetched_at`).
- A calendar day is an ISO date, as it is in India (`2026-08-15`).
- A weekly time has no date, so it carries the offset: `08:45:00+05:30`.

## What breaks an app

| Breaks                                                                                       | Does not                                 |
| -------------------------------------------------------------------------------------------- | ---------------------------------------- |
| Removing or renaming a route, parameter, claim, scope, field or error code                   | A new route, scope or optional parameter |
| Changing a type, a unit or a date format                                                     | A new field in a row, or a new claim     |
| A new required parameter, or a stricter check on an old one                                  | Accepting more than before               |
| Another issuer, algorithm or `aud`, or a new signing key without the old one in `/jwks.json` | A faster answer                          |
| A shorter lifetime                                                                           | A clearer `error_description`            |

`/docs` promises apps more than that for the resource API: a breaking change there gets a new path
(`/api/v2`), and the old one stays for a while.

A breaking change is a **major** version, needs a maintainer's agreement first, and says in the PR
what an app has to do.
