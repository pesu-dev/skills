---
name: navigate-codebase
description: Find where something happens in PESU OAuth2, or follow a flow end to end (a sign-in, a token, a scope, a resource call, a setting, a deploy). Use when you need to know which files matter before changing or explaining something.
---

# Finding your way around PESU OAuth2

Start with the repository map in `AGENTS.md`, then
`.agents/pesudev-skills/oauth2/docs/architecture.md`, then the code.

## Where to read, by question

| You want to know                           | Read, in order                                                                                                                                 |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Why a request never reached its route      | `src/proxy.ts`                                                                                                                                 |
| What an app may ask for at sign-in         | `src/app/oauth2/authorize/page.tsx`, then `src/lib/oidc/scopes.ts`                                                                             |
| What happens when a student signs in       | `src/app/api/internal/auth/login/route.ts`, then `AcademyClient` in `src/lib/academy/client.ts`                                                |
| What a consent writes                      | `src/app/api/internal/consent/route.ts`, `src/lib/session/vault-seal.ts`                                                                       |
| What is in a token, and how long it lives  | `src/lib/oidc/token-service.ts`, `src/lib/oidc/jwt.ts`, `src/lib/oidc/claims.ts`, the lifetimes in `src/lib/config.ts`                         |
| How a device signs in                      | `src/app/oauth2/device_authorization/route.ts`, `src/app/device/`, `src/app/api/internal/device/route.ts`, `exchangeDeviceCode`                |
| How a call to `/api/v1` is answered        | `src/lib/api/resource-route.ts`, `src/lib/api/guard.ts`, `src/lib/academy/session.ts`, `src/lib/academy/resources.ts`                          |
| What a developer can do with an app        | `src/app/portal/`, `src/app/api/internal/portal/`                                                                                              |
| What an admin can do                       | `src/app/admin/page.tsx`, `src/app/api/internal/admin/`                                                                                        |
| What a student can undo                    | `src/app/settings/`, `src/app/api/internal/settings/route.ts`                                                                                  |
| What `/docs` says, and where it comes from | `src/app/docs/docs-data.ts` (endpoints), `src/app/docs/docs-guides.tsx` (guides)                                                               |
| Which mails are sent                       | `git grep -n notifySubQuietly -- src/app`, then `src/lib/mailer/index.ts`                                                                      |
| What a setting does                        | `src/lib/config.ts`, then `git grep -n "config.<name>" -- src`                                                                                 |
| What CI or a deploy does                   | `.agents/pesudev-skills/oauth2/docs/ci-cd.md`, `.github/workflows/`                                                                            |
| Why it is built this way                   | `docs/superpowers/specs/`, `.agents/pesudev-skills/oauth2/docs/settled-questions.md`, then `git log -S '<name>' -- <file>` and the PR it names |

## Searching

```bash
git grep -n "<name>" -- src tests scripts docs         # tracked files only
git log -S '<text>' --oneline -- <path>                # the commit that added or removed it
```

- Next.js routes are folders: `/oauth2/token` is `src/app/oauth2/token/route.ts`. A `page.tsx` is a
  page, a `route.ts` answers requests.
- The same rule can be written in several places: a page, the route behind it and the device flow.
  Find all of them before you change one.
- The first spec names files of an older build. Search for the behaviour, not for its paths.

## Output

The files and functions involved in order, what passes between them, and which gates
(`.agents/pesudev-skills/oauth2/docs/architecture.md`) are on the path.
