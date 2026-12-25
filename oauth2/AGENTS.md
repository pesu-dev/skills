# PESU OAuth2

Instructions for coding agents working in the PESU OAuth2 repository (`pesu-dev/oauth2`). Read this
file first; it tells you where everything else is.

PESU OAuth2 is an unofficial OAuth 2.0 and OpenID Connect server for students of PES University. An
app sends the student here to "Sign in with PESU" and gets tokens back, so it never sees the
student's PESU Academy password. It is one Next.js app with three parts:

- **The authorization server**: authorization code with PKCE, refresh tokens and the device flow,
  under `/oauth2`.
- **The resource API**: the student's own PESU Academy data, read with their consent, under
  `/api/v1`.
- **The pages**: sign-in, consent, the developer portal, admin review, settings, and the API
  reference at `/docs`.

It runs on Render, as one staging and one production service, each with its own MongoDB Atlas
cluster. It holds real students' credentials: treat every change as a security change until you know
that it is not.

## Where the agent material lives

Everything below is in the `.agents/pesudev-skills` git submodule (the pesu-dev/skills repository).
If `.agents/pesudev-skills` is empty, run `git submodule update --init` first.

| What                    | Path                                             | Use                                              |
| ----------------------- | ------------------------------------------------ | ------------------------------------------------ |
| Skills (task playbooks) | `.agents/skills/<name>/SKILL.md`                 | Load the one that matches the task (index below) |
| Reference docs          | `.agents/pesudev-skills/oauth2/docs/<name>.md`   | How the system works, and what the rules are     |
| Roles                   | `.agents/pesudev-skills/oauth2/agents/<role>.md` | Personas for each phase of autonomous work       |

This file, the skills and the roles always name the reference docs in full
(`.agents/pesudev-skills/oauth2/docs/<name>.md`). Every other path is relative to the repository
root.

Never edit `AGENTS.md` or `.agents/` in this repository. They come from pesu-dev/skills; changes go
there as a PR. Never edit `.github/agents/` by hand either: it is generated from the roles by
`node scripts/sync_agents.mjs`, and CI fails when it is out of date.

## Quick reference

```bash
pnpm install                                 # Node 24 and pnpm; without Node, see setup-environment
.githooks/install.sh                         # once per clone
cp .env.example .env                         # then fill in the three secrets (never commit .env)
docker compose up -d --wait                  # local MongoDB, a replica set on 127.0.0.1:27017
pnpm dev                                     # http://localhost:3000

pnpm typecheck && pnpm lint                  # what the pre-commit hook runs
pnpm test:coverage                           # unit tests; fails below 95% coverage of src/
pnpm test:integration                        # real MongoDB in a container; needs Docker
pnpm build                                   # the production build
node scripts/check_version_bump.mjs          # every pull request raises the version
```

There is no `pnpm test`.

## Repository map

```
src/proxy.ts                         runs before every request: rate limits, CSRF, sign-in, CORS, /api/x aliases, headers
src/app/oauth2/                      authorize (a page), token, device_authorization, revoke, token-exchange
src/app/api/v1/                      the resource API and userinfo; each route is a few lines
src/app/api/internal/                what our own pages call: auth, consent, device, portal, admin, settings
src/app/{login,device,portal,admin,settings,docs,faq,privacy,terms}/   the pages
src/app/globals.css                  design tokens and base styles
src/components/ui/                   shared components
src/lib/oidc/                        scopes, claims, tokens, JWTs, discovery, device codes
src/lib/academy/                     client.ts talks to PESU Academy, session.ts opens the vault, resources.ts maps data
src/lib/api/                         requireScope and the resource route factory
src/lib/session/                     cookies, credentials waiting for consent, sealing them
src/lib/crypto/                      vault encryption, hashing, PKCE
src/lib/db/                          the connection, withTransaction, and one file per collection in models/
src/lib/config.ts                    every setting, read from the environment
src/lib/{rate-limit,mailer/,validation/,id/}   limits, notification mail, redirect URIs, id prefixes
tests/unit/                          mirrors src/; MongoDB and PESU Academy are mocked
tests/integration/                   whole flows against a real MongoDB
scripts/                             version check, seeding a client or an admin, the generated Copilot agents
docs/superpowers/specs/              the approved designs; the product rules are here
docs/plans/                          history only
.github/                             workflows, templates, CONTRIBUTING, SECURITY
```

## Rules that always apply

1. **Nothing secret leaves.** Never log, return, commit or paste a password, a PESU Academy session,
   a token, a client secret or its hash, or a real student's data. The vault is opened only in
   `src/lib/academy/session.ts`. (`.agents/pesudev-skills/oauth2/docs/security.md`)
1. **Every gate holds on every path, on the server.** Suspended client, testing client, deleted
   user, scope, mode and consent. A check in a page is a courtesy; the route behind it decides.
   (`.agents/pesudev-skills/oauth2/docs/architecture.md`)
1. **Claim one-time things atomically, and write what belongs together in one transaction**, with
   the session passed to every call in it. (`change-data-model`)
1. **Do not break the apps that use this.** Their contract is every route, parameter, claim, scope,
   error code and lifetime that `/docs` or discovery shows.
   (`.agents/pesudev-skills/oauth2/docs/api-contract.md`)
1. **The approved designs decide the product.** Read the spec in `docs/superpowers/specs/` before
   you change a flow, and `.agents/pesudev-skills/oauth2/docs/settled-questions.md` before you
   propose one. For the stack and the paths, trust the code: the first spec describes an older
   build.
1. **Only listed fields of PESU Academy's answers go out.** Never pass a raw object through.
   (`add-resource-endpoint`)
1. **Work against a local MongoDB.** Without `MONGODB_URI`, a local run connects to the staging
   cluster. Never point a script or a test at Atlas.
1. **PESU Academy is someone else's server.** Tests mock it. Sign in for real only when the human
   gave you a login for it, a few times at most, and never write that login down.
1. **Ask first** for a new dependency, a change to a workflow, a change to stored data, or anything
   a spec calls decided.
1. **Do what was asked, and nothing next to it.** Report other problems. Keep a pull request to one
   piece of functionality: large ones have been sent back here.
1. **Stage files by name.** Never `git add -A` or `git add .`, never `--no-verify`, and use pnpm,
   never npm or yarn.

## Contribution workflow

Clone `pesu-dev/oauth2` → branch `(github-username)/feature-description` from `origin/main` → change
with its tests → checks green → raise `version` in `package.json` → push the branch to
`pesu-dev/oauth2` → PR to **`main`** (never from a fork). There is no `dev` branch. Conventional
Commits: `feat:`, `fix:`, `docs:`, `style:`, `refactor:`, `test:`, `chore:`, `perf:`, `ci:`,
`build:`, `revert:`.

A merge to `main` deploys staging. A maintainer promotes staging to production by hand, and the
version in `package.json` becomes the release's tag. (`.agents/pesudev-skills/oauth2/docs/ci-cd.md`)

## Working autonomously

You may take a task all the way to an **open pull request** without a human. You may not merge, push
to `main` or to a branch you did not create, promote or deploy, touch a Render service, a GitHub
setting or an Atlas cluster, or weaken a check. Stop and hand back when a change breaks apps that
use the server, needs a change to stored data nobody asked for, contradicts a spec, or needs a
credential you do not have, or when a check still fails after three attempts. Start with the
`implement-feature` skill; the full lifecycle, definition of done and report format are in
`.agents/pesudev-skills/oauth2/docs/autonomous-workflow.md`. As GitHub Copilot's cloud agent, read
its "Copilot's cloud agent" section first.

## Skills

Each skill is `.agents/skills/<name>/SKILL.md`. If your tool loads skills from `.agents/skills`, or,
like Claude Code, from `.claude/skills` (a link to the same folder), use them that way; otherwise,
when a task matches a row below, open that `SKILL.md` and follow it.

| Skill                   | Use when                                                                                      |
| ----------------------- | --------------------------------------------------------------------------------------------- |
| `setup-environment`     | First time in a clone, no Node on the machine, or the environment is broken                   |
| `navigate-codebase`     | You need to find where something happens or understand a flow                                 |
| `triage-issue`          | Starting from a GitHub issue or a vague request                                               |
| `open-issue`            | Raising a new GitHub issue, or updating one                                                   |
| `write-spec`            | A new flow, scope family, collection or other decision that needs a design first              |
| `implement-feature`     | Any change end to end: the orchestrator for everything below                                  |
| `fix-bug`               | Something behaves wrongly; reproduce, fix, prove                                              |
| `refactor`              | Restructuring without behaviour change                                                        |
| `change-oidc-flow`      | Authorize, consent, token, refresh, device, revoke, JWTs or discovery                         |
| `change-scopes`         | A new or changed scope or claim, and the words the student consents to                        |
| `change-vault`          | Stored credentials: pending sign-ins, sealing, sessions, token exchange                       |
| `add-resource-endpoint` | New PESU Academy data under `/api/v1`, or a changed field in it                               |
| `change-academy-client` | The sign-in, refresh or dispatcher calls to PESU Academy                                      |
| `add-endpoint`          | Any other route: OAuth, portal, admin, settings                                               |
| `change-data-model`     | A collection, a field, an index or a transaction                                              |
| `change-ui`             | A page or a component                                                                         |
| `add-configuration`     | A new or changed environment variable                                                         |
| `update-dependencies`   | Adding, upgrading or removing a package, or a Node, pnpm or image version                     |
| `bump-version`          | Preparing any PR                                                                              |
| `update-docs`           | `/docs`, the specs, the README, CONTRIBUTING, `.env.example`, comments                        |
| `update-agent-skills`   | A merged change left `AGENTS.md`, a skill, role or reference doc stale; bumping the submodule |
| `write-tests`           | Adding or changing tests                                                                      |
| `run-checks`            | Running every check CI runs, and reporting the result truthfully                              |
| `run-locally`           | Running the server and trying a flow against it                                               |
| `test-in-browser`       | Looking at pages: states, themes, widths, keyboard, screenshots for a PR                      |
| `review-change`         | Reviewing a diff (yours or someone else's)                                                    |
| `review-pull-request`   | Reviewing or re-reviewing a contributor's PR for a maintainer, on GitHub                      |
| `security-review`       | Any change to a flow, a route, stored data, logging, configuration, dependencies or workflows |
| `open-pull-request`     | Committing, pushing the branch and opening the PR                                             |
| `address-review`        | Your PR has comments: decide, change, answer                                                  |
| `fix-ci`                | A GitHub Actions check failed                                                                 |
| `change-workflow`       | Editing a workflow or a script it runs, or adding a check                                     |
| `prepare-release`       | A maintainer is about to promote staging to production, or has just done it                   |
| `diagnose-production`   | Staging or production misbehaves                                                              |
| `connect-app`           | An app developer has a question, or one app cannot sign in or get data                        |
| `rotate-secret`         | A secret or key may be known to others, or has to be replaced                                 |

## Roles

In `.agents/pesudev-skills/oauth2/agents/`. Start each as a sub-agent if your tool supports it;
otherwise follow the file yourself for that phase. In GitHub Copilot each role is also a custom
agent (`.github/agents/<role>.agent.md`), selectable from the agent picker.

| Role                    | Does                                                                      |
| ----------------------- | ------------------------------------------------------------------------- |
| `planner`               | Turns a request into acceptance criteria and a concrete plan (read-only)  |
| `implementer`           | Writes the code to the plan                                               |
| `protocol-specialist`   | Owns the OAuth and OpenID Connect flows, tokens, consent and the vault    |
| `test-engineer`         | Writes the tests, proves they catch the fault, and runs the flow for real |
| `reviewer`              | Independent correctness and quality review of the diff (read-only)        |
| `security-auditor`      | Security and privacy review of the diff (read-only)                       |
| `docs-writer`           | Keeps `/docs`, the specs, the README and comments in step with behaviour  |
| `release-manager`       | Commits, bumps the version, pushes the branch, opens the PR               |
| `ci-investigator`       | Diagnoses failing checks and fixes those the change caused                |
| `incident-investigator` | Diagnoses problems on staging and production (read-only)                  |

## Reference docs

In `.agents/pesudev-skills/oauth2/docs/`: `architecture.md`, `api-contract.md`, `data-model.md`,
`academy.md`, `conventions.md`, `testing.md`, `security.md`, `settled-questions.md`, `ci-cd.md`,
`autonomous-workflow.md`, `known-issues.md` (read this before trusting something odd in the repo).
