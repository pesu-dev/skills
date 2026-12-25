---
name: change-scopes
description: Add, change or remove a PESU OAuth2 scope or claim - the registry, what it releases in the ID token and userinfo, the consent screen's words, discovery and docs - so that a student knows exactly what they allow. Use when an app needs something new about a student, or when consent wording is wrong.
---

# Scopes and claims

`SCOPES` in `src/lib/oidc/scopes.ts` is the one list. Parsing, discovery and the resource rows of
the consent screen come from it. The student decides on the screen: there is no approval by an
admin, and no list of allowed scopes per app.

## Should it exist?

- Can an existing scope carry it? Data a student would not expect under that scope's words needs a
  scope of its own: a consent given last month must not start to release more.
- Name data scopes `<resource>:read`. Identity scopes follow OpenID Connect where it has a name
  (`email`, `phone`).
- Is it more than the app needs? Offer the small piece: `name` exists apart from `profile` for that
  reason.
- A new family of scopes needs `write-spec`.

## A new identity scope or claim

1. `SCOPES`, and `IDENTITY_SCOPES` for a scope: `kind: 'identity'`, `requiresDelegated: false`, and
   the claim names.
1. `profileClaims` in `src/lib/oidc/claims.ts`: only when the scope was granted, and left out when
   the student has no value.
1. A new stored field: `src/lib/db/models/user.ts`, filled at sign-in in
   `src/app/api/internal/auth/login/route.ts` from what `mapProfile` returns
   (`change-data-model`). Students who signed in before do not have it until they sign in again.
1. **The rows of the consent screen are written by hand** for identity scopes, in
   `src/app/oauth2/authorize/consent-client.tsx`. The registry's words are not enough.
1. `/docs`: the guides' scope table, and the samples of the ID token and userinfo.

## A new resource scope

`add-resource-endpoint` has the endpoint. For the scope: `kind: 'resource'`,
`requiresDelegated: true`, and `claims` with the paths. The consent screen, discovery and mode
follow from that.

## The words

A student reads them in a few seconds, on a phone.

- `consentLabel`: a verb and the thing. "Read your attendance".
- `description`: exactly what is included, in one sentence. "ISA marks, ESA grades, SGPA, CGPA and
  credits." If it says less than what is released, it is a bug, and a serious one.
- `sensitive: true` for what would hurt if it leaked: marks, a phone number.
- Follow "Words" in `.agents/pesudev-skills/oauth2/docs/conventions.md`.

## Changing or removing one

- Releasing more under an existing scope is not allowed without asking the student again. Make a new
  scope.
- Removing or renaming one breaks apps silently: unknown scopes are dropped, so the app gets a token
  without it. It is a breaking change, and stored consents still have the old name.

## Prove it

- Unit: granted, not granted, and granted with no value (`tests/unit/lib/oidc/claims.test.ts`,
  `tests/unit/lib/oidc/scopes.test.ts`, `tests/unit/app/authorize-scopes.test.tsx`).
- Run a sign-in with the new scope and one without, and compare userinfo.
- Look at the consent screen with it alone, and with every scope (`test-in-browser`).
- Read `/privacy` and `/faq` against what is now collected and released.
