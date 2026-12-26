# ask-pesu

Instructions for coding agents working in the ask-pesu repository (`pesu-dev/ask-pesu`). Read this
file first; it tells you where everything else is.

ask-pesu answers questions about PES University from r/PESU discussions. It is a monorepo with two
services that share one Qdrant collection:

- **AskPESU** (`services/api`) reads the collection: a FastAPI app that runs a retrieval-augmented
  generation pipeline behind `POST /ask`, and serves the React frontend in `services/api/frontend`.
- **AskPESU DB** (`services/db`) writes it: a listener that indexes new r/PESU comments, and scripts
  that backfill history from a Reddit dump.

They run on three Hugging Face Spaces: `askpesu` (production api), `askpesu-dev` (the api from
`dev`) and `askpesu-db` (the only writer).

## Where the agent material lives

Everything below is in the `.agents/pesudev-skills` git submodule (the pesu-dev/skills repository).
If `.agents/pesudev-skills` is empty, run `git submodule update --init` first.

| What                    | Path                                               | Use                                              |
| ----------------------- | -------------------------------------------------- | ------------------------------------------------ |
| Skills (task playbooks) | `.agents/skills/<name>/SKILL.md`                   | Load the one that matches the task (index below) |
| Reference docs          | `.agents/pesudev-skills/ask-pesu/docs/<name>.md`   | What an agent needs beyond the repository's docs |
| Roles                   | `.agents/pesudev-skills/ask-pesu/agents/<role>.md` | Personas for each phase of autonomous work       |

This file, the skills and the roles always name the reference docs in full
(`.agents/pesudev-skills/ask-pesu/docs/<name>.md`). Every other path is relative to the repository
root, so `docs/<name>.md` is the repository's own documentation. Those docs are thorough and kept
current: read them for how the system works.

Never edit `AGENTS.md` or `.agents/` in this repository. They come from pesu-dev/skills; changes go
there as a PR. Never edit `.github/agents/` by hand either: it is generated from the roles by
`uv run python scripts/sync_agents.py`, and a pre-commit hook fails when it is out of date.

## Quick reference

```bash
uv sync --extra api --extra db               # install both services and the tools (Python 3.12, via uv)
cp .env.example .env                         # then fill it in, unquoted (never commit .env)
uv run pre-commit install                    # hooks run on commit
uv run pre-commit run --all-files            # ruff, file hygiene, Markdown links, the generated agents
uv run python scripts/check_duplication.py   # files that must agree, still agree

cd services/api && ENV=test uv run python -m app.app   # http://localhost:7860, canned answers, no credentials
cd services/api && uv run python -m app.app            # the real pipeline: needs .env, spends inference credits

cd services/api/frontend && npm ci && npm run dev      # http://localhost:8080, proxies to the api
npm run typecheck && npm test                          # in services/api/frontend
```

There is no Python test suite, by decision, so a green CI run does not mean the behaviour was
checked. `.agents/pesudev-skills/ask-pesu/docs/verification.md` says how to check a change.

## Repository map

```
conf/collection.yaml                 the Qdrant contract both services obey: embedding model, vectors, payload keys
services/api/app/rag.py              the pipeline: rewrite, expand, search, deduplicate, rerank, rank, generate
services/api/app/app.py              routes, startup, static files, test_stream() (the ENV=test answer)
services/api/app/quota.py            a cooldown per model after the provider refuses for quota
services/api/app/local_llm.py        answering from a local ollama (LLM_MODE=ollama)
services/api/app/contract.py         reader side of the contract
services/api/app/models/             request and response schemas; services/api/app/docs/ has their OpenAPI examples
services/api/conf/config.yaml        prompts, models, retrieval, reranking and limits
services/api/frontend/               Vite, React 18, TypeScript, shadcn/ui; src/lib/api.ts reads the stream
services/db/app/app.py               the Reddit listener, and its status routes
services/db/app/utils.py             thread rendering and point ids, shared with the backfill
services/db/app/contract.py          writer side of the contract
services/db/scripts/                 the backfill: generate_processed_data.py, then populate_db.py
notebooks/backfill.ipynb             the same backfill, for a hosted GPU
scripts/check_duplication.py         checks the pairs of files that must agree
scripts/check_links.py               checks links in Markdown files (a pre-commit hook)
scripts/sync_agents.py               generates .github/agents/ (Copilot custom agents) from the roles
pyproject.toml, uv.lock              dependencies of both services, and ruff's settings
requirements.txt                     compiled from pyproject.toml; what both images install
docs/                                the repository's own docs; docs/decisions/ records settled decisions
.github/                             workflows, the deploy action, PR and issue templates, CONTRIBUTING
```

## Rules that always apply

1. **Never write to `ask-pesu-prod`.** Only the deployed `askpesu-db` Space does. Starting
   `services/db` or running `populate_db.py` writes to whatever `QDRANT_COLLECTION` names, so do
   either only when asked, and only against `ask-pesu-dev`. Never delete or recreate a collection
   you did not create. (`.agents/pesudev-skills/ask-pesu/docs/security.md`)
1. **Do what was asked, and nothing next to it.** If an issue's premise turns out to be false, stop
   and say so; do not redefine the task. Report other problems you notice. Do not fix them, and do
   not open issues for them unless asked.
1. **Settled questions stay settled.** Read `docs/decisions/README.md` before changing retrieval,
   ranking, storage, limits or deployment, and
   `.agents/pesudev-skills/ask-pesu/docs/settled-questions.md` before proposing an experiment. A
   change that contradicts either needs a maintainer first.
1. **A changed value in `conf/collection.yaml` means re-indexing everything**, so a maintainer
   decides. Comments in it are free to change. (`change-collection-contract`)
1. **Change both sides of every pair that must agree.** `scripts/check_duplication.py` checks six;
   others nothing checks, such as the `TITLE:` / `CONTENT:` / `COMMENT TREE:` layout and
   `test_stream()`. (`.agents/pesudev-skills/ask-pesu/docs/contracts.md`)
1. **Run the path, do not just read it.** This repository has often had code that looked live and
   could not run. Verify with the cheapest thing that proves the change: `ENV=test`, then a local
   ollama, then real inference, a few questions at a time. Never loop against a live Space.
   (`.agents/pesudev-skills/ask-pesu/docs/verification.md`)
1. **`generate()` never raises, and `done` is always the last event.** The 200 is already sent, so
   every failure becomes an `error` event. (`change-pipeline`)
1. **Comments and docs state what the code does, now.** No arguing for a value, no history, no
   measurements. (`.agents/pesudev-skills/ask-pesu/docs/conventions.md`)
1. **Shared files exist once, at the repository root.** Never commit the copies a Docker build or a
   deploy puts in `services/api/` or `services/db/`.
1. **Do not add Python tests, a rate limit or a new dependency** unless the issue asks for it. The
   missing test suite is a decision (pesu-dev/ask-pesu#126 asks to revisit it).
1. **Never print, log or commit a key**, a `.env` value or a Reddit secret, and do not copy real
   users' questions out of the logs.

## Contribution workflow

Find or open an issue and comment on it to claim it → clone `pesu-dev/ask-pesu` → branch from
`origin/dev` → change → checks green → push the branch to `pesu-dev/ask-pesu` → PR to **`dev`** that
closes the issue (never from a fork, `dev` or `main`, never to `main`). Conventional Commits
(`feat:`, `fix:`, `docs:`, `refactor:`, `ci:`, `chore:`, `!` for breaking) with bodies that explain
why. There is no version to bump.

A merge to `dev` deploys the api to `askpesu-dev`. Production deploys are started by a maintainer,
rarely and in batches, and they are the only thing that deploys `services/db`: **a change to
`services/db` first runs in production**, so its PR says so.
(`.agents/pesudev-skills/ask-pesu/docs/ci-cd.md`)

## Working autonomously

You may take a task all the way to an **open pull request** without a human. You may not merge, push
to `dev`/`main` or to a branch you did not create, start a deploy, write to Qdrant, pause or restart
a Space, change repository settings, or weaken checks. Stop and hand back when a change breaks the
API or the contract, contradicts a decision, or needs credentials you do not have, or when a check
still fails after three attempts. Start with the `implement-feature` skill; the full lifecycle,
definition of done and report format are in
`.agents/pesudev-skills/ask-pesu/docs/autonomous-workflow.md`. As GitHub Copilot's cloud agent, read
its "Copilot's cloud agent" section first.

## Skills

Each skill is `.agents/skills/<name>/SKILL.md`. If your tool loads skills from `.agents/skills`, or,
like Claude Code, from `.claude/skills` (a link to the same folder), use them that way; otherwise,
when a task matches a row below, open that `SKILL.md` and follow it.

| Skill                        | Use when                                                                                      |
| ---------------------------- | --------------------------------------------------------------------------------------------- |
| `setup-environment`          | First time in a clone, or the environment is broken                                           |
| `navigate-codebase`          | You need to find where something happens or understand a flow                                 |
| `triage-issue`               | Starting from a GitHub issue or a vague request                                               |
| `open-issue`                 | Raising a new GitHub issue, or rewriting one that has gone out of date                        |
| `implement-feature`          | Any change end to end: the orchestrator for everything below                                  |
| `fix-bug`                    | Something behaves wrongly; reproduce, fix, prove                                              |
| `refactor`                   | Restructuring without behaviour change                                                        |
| `change-pipeline`            | Anything in `services/api/app/rag.py`: retrieval, reranking, ranking, context, streaming      |
| `change-prompts`             | Any prompt, model or token budget                                                             |
| `change-api`                 | A route, a request or response field, a stream event, quota handling                          |
| `change-frontend`            | Anything in `services/api/frontend`                                                           |
| `change-collection-contract` | The embedding model, vectors, payload keys or document text                                   |
| `change-ingestion`           | The listener, or the backfill scripts                                                         |
| `add-configuration`          | A new or changed environment variable or `rag.*` setting                                      |
| `update-dependencies`        | Adding, upgrading or removing a Python or npm package, or a tool version                      |
| `update-docs`                | `docs/`, a README, a decision record, docstrings and comments                                 |
| `update-agent-skills`        | A merged change left `AGENTS.md`, a skill, role or reference doc stale; bumping the submodule |
| `run-locally`                | Running the api, the frontend, the listener or an image, and trying it                        |
| `run-checks`                 | Running every check CI runs, and reporting the result truthfully                              |
| `compare-answers`            | Showing what a prompt, model or pipeline change does to real answers                          |
| `measure-retrieval`          | Measuring whether a retrieval change brings the right threads to the model                    |
| `run-backfill`               | Re-indexing from a Reddit dump                                                                |
| `review-change`              | Reviewing a diff (yours or someone else's)                                                    |
| `review-pull-request`        | Reviewing or re-reviewing a contributor's PR for a maintainer, on GitHub                      |
| `security-review`            | Any change to input handling, prompts, logging, credentials, dependencies or workflows        |
| `open-pull-request`          | Committing, pushing the branch and opening the PR                                             |
| `address-review`             | Your PR has comments: decide, change, answer                                                  |
| `fix-ci`                     | A GitHub Actions check failed                                                                 |
| `change-workflow`            | Editing a workflow or a script it runs, or adding a check                                     |
| `prepare-release`            | A maintainer is about to deploy to production, or has just deployed                           |
| `diagnose-production`        | A Space misbehaves: wrong answers, errors, no new threads                                     |

## Roles

In `.agents/pesudev-skills/ask-pesu/agents/`. Start each as a sub-agent if your tool supports it;
otherwise follow the file yourself for that phase. In GitHub Copilot each role is also a custom
agent (`.github/agents/<role>.agent.md`), selectable from the agent picker.

| Role                    | Does                                                                              |
| ----------------------- | --------------------------------------------------------------------------------- |
| `planner`               | Turns a request into acceptance criteria and a concrete plan (read-only)          |
| `implementer`           | Writes the code to the plan                                                       |
| `rag-specialist`        | Owns retrieval, ranking, prompts and the contract, and the evidence for changes   |
| `test-engineer`         | Proves the change works, without a Python test suite, and reports what was proven |
| `reviewer`              | Independent correctness and quality review of the diff (read-only)                |
| `security-auditor`      | Security, privacy and cost review of the diff (read-only)                         |
| `docs-writer`           | Keeps `docs/`, the READMEs, OpenAPI examples and comments in step with behaviour  |
| `release-manager`       | Commits, pushes the branch, opens the PR                                          |
| `ci-investigator`       | Diagnoses failing checks and fixes those the change caused                        |
| `incident-investigator` | Diagnoses problems on the Spaces (read-only)                                      |

## Reference docs

In `.agents/pesudev-skills/ask-pesu/docs/`: `architecture.md`, `contracts.md`, `conventions.md`,
`verification.md`, `settled-questions.md`, `ci-cd.md`, `security.md`, `autonomous-workflow.md`,
`known-issues.md` (read this before trusting something odd in the repo).
