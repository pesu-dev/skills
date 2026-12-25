---
name: add-configuration
description: Add, change or remove a PESU OAuth2 environment variable or built-in limit - its place in the config schema, its default, the check outside local, .env.example, tests and what a maintainer has to set on Render before the merge. Use whenever a value should differ between environments, or a secret or switch is needed.
---

# Adding or changing a setting

## Does it need one?

| The value                                      | Belongs in                                    |
| ---------------------------------------------- | --------------------------------------------- |
| Is secret, or differs between staging and prod | An environment variable                       |
| Is part of the contract, such as a lifetime    | A default in `ConfigSchema`, with no variable |
| Is the same everywhere and known to one module | A named constant in that module               |
| Belongs to one app or student                  | A field in MongoDB (`change-data-model`)      |

A setting nobody will change is one more thing to understand. Prefer the constant.

## A variable

1. `src/lib/config.ts`: a field in `ConfigSchema` in `camelCase`, and the variable in `getConfig()`.
1. **Required outside `local`?** Add it to `missing`, so that the app says what is absent. Locally
   it works without it, or fails with a message that names it.
1. Read it with `getConfig()`, inside a request. At module level it runs during the build, without
   any variables. `ACADEMY_MENU_IDS` and `TOKEN_SIGNING_KEY_ID` are read straight from the
   environment; do not add another.
1. Never give a secret a default that also works in production, and never put one in a
   `NEXT_PUBLIC_` name: those are sent to browsers.
1. `.env.example`: what it is for, how to get or make a value, whether it is optional. No real
   value.
1. The README or CONTRIBUTING, if someone setting up needs to know.

## Before the merge

**A merge deploys staging within minutes.** If a required variable is missing there, `/health` still
answers `ok` while every other route fails. So the PR says, at the top of its notes:

- the name, what it is for, and how to make a value;
- that a maintainer has to set it on the staging service **before the merge**, and on production
  before the next promotion;
- what happens without it.

Never ask for the value, and never suggest that staging and production share one.

## Changing or removing

- A lifetime or a limit is part of the contract
  (`.agents/pesudev-skills/oauth2/docs/api-contract.md`): shorter or lower breaks apps.
- Changing `SESSION_SECRET` signs everybody out. Changing `VAULT_MASTER_KEY` makes every stored
  credential useless. Changing the signing key makes every token invalid. Those are a maintainer's,
  with a plan.
- Remove a variable in the release after the one that stops reading it.

## Prove it

`tests/unit/lib/config.test.ts`: the default, a value that is set, and the failure for `staging` and
`prod` without it. Put the environment back afterwards. Then start the server with the value and see
its effect, and `pnpm build` with nothing set.
