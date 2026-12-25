# Security and privacy

`.github/SECURITY.md` has the scope and how to report a vulnerability. **Never describe one in a
public issue, pull request, commit or this repository's docs.** Tell the human who asked for the
work, privately.

## What there is to protect

| Asset                                    | If it leaks or breaks                                                         |
| ---------------------------------------- | ----------------------------------------------------------------------------- |
| PESU Academy passwords, in the vault     | Somebody can act as the student everywhere the password works                 |
| The vault key, `VAULT_MASTER_KEY`        | Every vault document can be opened. Losing it makes them all useless          |
| The signing key                          | Anyone can make tokens that every app accepts                                 |
| `SESSION_SECRET`                         | Anyone can sign in here as any student, admins included                       |
| `TOKEN_EXCHANGE_SECRET`                  | With a token of the first-party client, a student's PESU Academy session      |
| Client secrets, codes and refresh tokens | One app can act as another, or keep access it should have lost                |
| Students' data                           | Marks, attendance and phone numbers reach somebody the student did not choose |

## Rules for code

**Credentials**

- The password is used in four places: sign-in, sealing it after a delegated consent, the settings
  route when the student gives a new one, and `src/lib/academy/session.ts`. It is never returned,
  logged, put in a cookie or passed to an app, and token exchange does not return it or the refresh
  token either.
- An identity-only sign-in leaves no `vault` document.
- Use `seal` and `open` from `src/lib/crypto/envelope.ts`. Do not write other cryptography.
- Compare secrets with `crypto.timingSafeEqual` or `verifyClientSecret`, never `===`.
- A client secret is shown once, when it is made. Its hash stays in the database: leave it out of
  every answer.

**Requests**

- Take the student from the verified cookie or token, never from the body, a parameter or a header.
- Check that the caller owns the client, in the database query itself:
  `{ client_id: clientId, owner_sub: session.sub }`. Answer 404 for somebody else's.
- Check types before a value reaches a query. An object where a string belongs can be a MongoDB
  operator.
- Redirect only to a registered redirect URI, or to a path on this site that the sign-in route
  accepts.
- A new route that changes something for a signed-in student belongs under `/api/internal/portal`,
  `/api/internal/settings` or `/api/internal/admin`, where the proxy checks the origin and the
  session. One that anybody can call needs a rate limit.
- Never change state on a GET.

**Answers and logs**

- List the fields you return. Do not return a document from the database as it is.
- Do not put the text of an exception in an answer. It can name hosts or quote data.
- Log what happened and to which `sub` or `client_id`. Never log a password, token, code, cookie,
  request body, or an answer of PESU Academy.
- Send `Cache-Control: no-store` with anything that carries a token or a student's data.
- React escapes what it renders. Do not add `dangerouslySetInnerHTML`.

**Losing access**

Revoking, suspending, rotating a secret and deleting an account take effect at once, wherever the
code can check. When you add something that grants access, add how it ends, and an integration test
that it does.

## Rules for workflows

A pull request runs its own version of the workflow files before anyone reviews it, and the branches
are in this repository.

- Jobs that run on `pull_request` keep `contents: read` and use no secret. The image build has
  `packages: write` and pushes nothing.
- Pass `github.event.*` text to a script through `env:`, never inside `run:`.
- Do not add `pull_request_target`.
- The deploy environments accept `main` only. Keep it so.

## Handling credentials

- `.env`, `.pem` files and `scratch/` are ignored by git. Never commit, print or attach them. Read a
  secret only by letting the program load it.
- Make local secrets with `openssl rand -hex 32`. Never copy one from staging or production.
- Ask a maintainer for access; never search the machine for a credential.
- A real PESU Academy login may be used only if the human gave it to you for this task: in the
  environment of a command, or typed into the page. Never put it in a file.
- Redact `sub`, names, PRNs, tokens and cluster hosts in anything you quote or upload. A screenshot
  shows invented values.
- A secret that was committed or pasted is no longer secret, even after a force-push. Tell a
  maintainer at once, and load `rotate-secret`.
