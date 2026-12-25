---
name: update-docs
description: Bring PESU OAuth2's documentation in step with the code - the public API reference and guides at /docs, the specs, README, CONTRIBUTING, .env.example, privacy and FAQ pages, and comments. Use after any change to behaviour, configuration or workflow, or for a docs-only fix.
---

# Updating documentation

## Where each fact lives

Each fact has one owner. Others link to it.

| Fact                                       | Place                                                                             |
| ------------------------------------------ | --------------------------------------------------------------------------------- |
| Endpoints, parameters, answers, samples    | `src/app/docs/docs-data.ts`: `createEndpoints`, and `RESOURCE_DOCS` for `/api/v1` |
| How to use them, with example apps         | `src/app/docs/docs-guides.tsx`                                                    |
| Scopes and their words                     | `src/lib/oidc/scopes.ts`                                                          |
| What is collected, stored, shared, deleted | `src/app/privacy/page.tsx`, and `src/app/faq/page.tsx` in short                   |
| Rules for developers                       | `src/app/terms/page.tsx`                                                          |
| Decisions, and why                         | The spec in `docs/superpowers/specs/`                                             |
| What the project is, how to start it       | `README.md`                                                                       |
| How to contribute, access to the clusters  | `.github/CONTRIBUTING.md`, `.github/PULL_REQUEST_TEMPLATE.md`                     |
| How to report a vulnerability              | `.github/SECURITY.md`                                                             |
| Environment variables                      | `.env.example`                                                                    |
| Scripts                                    | `scripts/README.md`                                                               |
| Which test file covers what                | `tests/README.md`                                                                 |

`docs/plans/` and `docs/superpowers/plans/` are history. Do not update them.

## Steps

1. List what changed. Search for every name, and for sentences that describe the old behaviour
   without naming it: `git grep -n "<word>" -- ':!pnpm-lock.yaml'`.
1. Edit the owner of the fact. Delete copies elsewhere, or turn them into links.
1. Check the comments near the change.
1. Run each command, and send each sample request to a local server.
1. Open `/docs` and use "Try it" and "Copy for LLM" on what you changed. The copied text is made
   from the same data, so a table that breaks shows up there.

## The public reference

- It is written for a developer who has never seen this repository. No file names, no collections,
  no internal routes, and nothing about token exchange.
- Every sample has the shape of a real answer and invented values. A sample is copied, so it has to
  work: the right path, PKCE, a placeholder for the secret.
- Each error a developer can meet, with what to do about it.
- `tests/unit/app/docs.test.ts` checks parts of it. Extend it for a new kind of entry.

## Privacy, FAQ, terms, consent

Compare them with the code sentence by sentence whenever something is stored, released, kept longer
or sent somewhere new. If they would promise less privacy than before, the human decides, not you.

## Style

Short sentences and plain words. State what is true now: no history, no plans, no praise. Follow
"Words" in `.agents/pesudev-skills/oauth2/docs/conventions.md`.

## Not here

- `AGENTS.md`, `.agents/` and `.github/agents/`: `update-agent-skills`.
- Something wrong in the docs that your task does not touch: report it.
