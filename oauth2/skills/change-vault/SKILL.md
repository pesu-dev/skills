---
name: change-vault
description: Change how PESU OAuth2 keeps and uses students' PESU Academy credentials - pending credentials between sign-in and consent, sealing, the vault document, session renewal, token exchange, deletion - without ever exposing a password. Use for any change to src/lib/crypto/envelope.ts, src/lib/session, src/lib/academy/session.ts or the token exchange route.
---

# The credential vault

This is the most sensitive code in the project. Read
`.agents/pesudev-skills/oauth2/docs/security.md` first, and tell the human before you start if the
change alters **what** is stored, **who** can open it or **how long** it lives. Those need a spec.

## The life of a credential

| Stage                   | Where                                                                                                              | Rule                                                                      |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------- |
| Typed in                | `src/app/api/internal/auth/login/route.ts`                                                                         | Sent once to PESU Academy, then dropped unless the flow is delegated      |
| Waiting for the consent | `pendingCredentialStore`, in memory for 10 minutes. The `pesu_pending` cookie holds only the `sub` and a random id | Taken out with `pop`, also when the student denies                        |
| Sealed                  | `sealPendingCredentials`, in the same transaction as the consent                                                   | No document without a delegated consent                                   |
| Used                    | `getAcademySession` and `withAcademySession` in `src/lib/academy/session.ts`                                       | The only place that opens it for use. Callers get a session               |
| Updated                 | `PATCH` of `src/app/api/internal/settings/route.ts`, after the new password worked at PESU Academy                 | Sealed again with a fresh key                                             |
| Exchanged               | `src/app/oauth2/token-exchange/route.ts`, for the first-party client only                                          | Returns a session. Never the password, never PESU Academy's refresh token |
| Deleted                 | The same settings route: on request, with the last delegated consent, and with the account                         | Gone at once, not marked                                                  |

## Encryption

`seal` makes a new random key for each document, encrypts with AES-256-GCM, and wraps that key with
one derived from `VAULT_MASTER_KEY`. Each has its own nonce.

- Seal again on every write. Never reuse a nonce or a data key, and never update one of the four
  binary fields alone.
- `key_version` is stored, but there is only version 1, and `open` does not look at it. Keeping the
  documents through a change of the master key means opening and sealing each with both keys at
  hand. It is not built, and needs a spec. Without it, a new key makes them useless:
  `rotate-secret`.
- What is inside is JSON (`VaultPlaintext`). Old documents lack newer fields: read them as optional,
  as `refresh_token` is.
- Do not log a `VaultCryptoError` together with anything from the document.

## Easy to get wrong

- **The memory of waiting credentials is lost on a restart**, and each deploy is one. The student
  then signs in again. Do not "fix" that by putting the password in a cookie or in MongoDB.
- Sign-in decides early whether to keep the password. A new kind of delegated flow needs a branch
  there too, or its consent fails with "credentials missing".
- A vault belongs to the student, not to an app. Two apps share it, so deleting it for one ends the
  other's access to data as well.
- Two calls can renew the same session at once. The last write wins, and both sessions work.
- Renew with the refresh token first. The password is the last resort.

## Prove it

- Integration tests against the real MongoDB: nothing in `vault` after an identity sign-in, one
  document after a delegated one, none after the last consent is revoked.
- Look at the raw document in a test: no part of the password or the session is readable in it.
- Search the answers and the logged lines of each changed path for the test password.
- `security-review`, by someone or something other than the author.
