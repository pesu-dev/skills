---
name: change-oidc-flow
description: Change how PESU OAuth2 gives, exchanges or ends access - authorize, consent, code exchange, refresh, device flow, revoke, JWTs, signing keys, discovery - without breaking apps or opening a hole. Use for any change under src/app/oauth2, src/lib/oidc or the consent and device routes, and when a library cannot complete a sign-in.
---

# Changing an OAuth or OpenID Connect flow

Read first: the flow in `.agents/pesudev-skills/oauth2/docs/architecture.md`, the contract in
`.agents/pesudev-skills/oauth2/docs/api-contract.md`, and the spec. A new grant or a new way to sign
in needs `write-spec` before code.

## 1. Know the rule

Find it in the standard, and cite the section in the PR and, if the code looks odd without it, in a
comment.

| Topic                             | Standard                       |
| --------------------------------- | ------------------------------ |
| Codes, tokens, errors             | RFC 6749                       |
| PKCE                              | RFC 7636                       |
| Bearer tokens, `WWW-Authenticate` | RFC 6750                       |
| Revocation                        | RFC 7009                       |
| Device flow                       | RFC 8628                       |
| Current advice on attacks         | RFC 9700                       |
| ID token, userinfo, discovery     | OpenID Connect Core, Discovery |

A few choices are ours on purpose: PKCE for every client, `openid` always required, authorize errors
shown on our page, `mode`, and unknown scopes dropped.

## 2. Find every place

| A change to                     | Has to be made in                                                                                                                       |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| What an authorize request needs | `src/app/oauth2/authorize/page.tsx` **and** `src/app/api/internal/consent/route.ts`: a student can post to the second without the first |
| Who may authorize               | Both of those, `src/app/api/internal/device/route.ts`, and `src/app/device/page.tsx` if the page shows it                               |
| What a repeated sign-in skips   | The existing-consent branch at the end of `src/app/oauth2/authorize/page.tsx`. It issues a code with no screen, so it needs every gate  |
| How clients prove themselves    | `parseTokenRequestParams`, `authenticateClientForToken`, and the copy in `src/app/oauth2/revoke/route.ts`                               |
| What is in a token              | `src/lib/oidc/jwt.ts`, `profileClaims`; the code, refresh and device grants all mint them                                               |
| Routes, grants, methods         | `buildOpenIdConfiguration`, `OIDC_ROUTES` and the limits in `src/proxy.ts`                                                              |
| Any of it                       | `src/app/docs/docs-data.ts` and the guides in `src/app/docs/docs-guides.tsx`                                                            |

## 3. Rules that must survive

- **Nothing goes to a redirect URI before it is checked against the registered ones.** Until then,
  show an error on our page.
- Codes and device codes are claimed with one atomic delete. Refresh tokens are claimed with a
  condition on `revoked_at`, in a transaction, and a second use ends the family.
- A refused exchange still uses up the code. Do not put it back.
- A refresh keeps the scopes and the end date of the first sign-in, or fewer. Never more.
- Consent, vault and code are written in one transaction.
- `state` and `nonce` come back unchanged. The `nonce` goes in the ID token only.
- Token answers have `Cache-Control: no-store`, and errors use the standard's codes.
- The issuer comes from `getConfig().issuerUrl`.
- The answer to a wrong secret, an unknown client or a used code does not say more than it does now.

## 4. Signing keys

`/jwks.json` publishes one key, and this server checks access tokens with the same one. So replacing
it ends every token that is out, and apps recover only through a refresh or a new sign-in. A
rotation that nobody notices has to publish both keys first, then sign with the new one, and remove
the old one after the longest token has expired. That is not built: treat it as a feature with a
spec, and never change the key or `TOKEN_SIGNING_KEY_ID` on the side. After a leak, `rotate-secret`
has what to do with what there is.

## 5. Prove it

- Unit tests for each refusal, with its status and `error`.
- Integration tests for the flow, two requests at once, and access ending (`write-tests`).
- `run-locally`'s script for `code` and `device`, unchanged: it is what an existing app does. If a
  step has to change, that is a breaking change.
- With a real OpenID Connect library, if the change touches discovery, the ID token or client
  authentication: `connect-app` has a small app for that. Say which library, and its version.

Then `security-review`, always.
