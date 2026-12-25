---
name: update-docs
description: Bring ask-pesu's documentation in step with the code - docs/ pages, decision records, the READMEs that Hugging Face shows, OpenAPI examples, .env.example, docstrings and comments - in the project's plain style. Use after any change to behaviour, configuration or workflow, or for a docs-only fix.
---

# Updating documentation

## Where each fact lives

Each fact has one page. Others link to it.

| Fact                                      | Place                                                                                                   |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| How a question is answered                | `docs/pipeline.md`, and the module docstring of `services/api/app/rag.py`                               |
| Routes, fields, stream events             | `docs/api.md`, `Field` descriptions in `services/api/app/models/`, examples in `services/api/app/docs/` |
| Settings and variables                    | `docs/configuration.md`, `.env.example`, comments in `services/api/conf/config.yaml`                    |
| What is stored, collections, keys         | `docs/collection-contract.md`, comments in `conf/collection.yaml`                                       |
| The listener and the backfill             | `docs/ingestion.md`, and the first cells of `notebooks/backfill.ipynb`                                  |
| The UI                                    | `docs/frontend.md`                                                                                      |
| What happens when something fails         | `docs/failure-handling.md`                                                                              |
| Setup, running, checks                    | `docs/development.md`                                                                                   |
| Workflows, deploys, Spaces, rollback      | `docs/ci-cd.md`                                                                                         |
| The repository's layout                   | `docs/architecture.md`                                                                                  |
| Why it is this way, and what was rejected | A record in `docs/decisions/`                                                                           |
| How to contribute                         | `.github/CONTRIBUTING.md`, `.github/PULL_REQUEST_TEMPLATE.md`                                           |
| What each Space is                        | `services/api/README.md`, `services/db/README.md`: their frontmatter configures the Space               |

## Steps

1. List what changed. Search for every name, and for sentences that describe the old behaviour
   without naming it: `git grep -n "<word>" -- '*.md' '*.yaml' '*.py' '*.ts' '*.tsx' .env.example`.
1. Edit the page that owns the fact. Delete copies elsewhere, or turn them into links.
1. Check comments and docstrings near the change, and above every value you changed.
1. Run each command you wrote down.
1. `uv run python scripts/check_links.py`. It checks links between Markdown files, and their
   anchors: a renamed heading breaks links to it.

## Style

The table in `.agents/pesudev-skills/ask-pesu/docs/conventions.md` applies to docs as well: state
what is true, and leave out the case for it, the history and the measurements. Also:

- `docs/README.md` defines the terms (thread, document, post, point). Use them that way.
- Prose wraps at about 100 columns. Write links relative to the file.
- Headings are found by link, so rename one only for a reason.
- In a service README, change the frontmatter only on purpose. `check_duplication.py` checks that it
  names the embedding model.

## A decision record

Write one when a maintainer has decided something that somebody would otherwise propose again. Copy
an existing record, take the next number, keep its four sections, link the issue with the evidence,
and add it to the table in `docs/decisions/README.md`. A replaced record is marked "Superseded by
NNNN", not deleted. An agent drafts a record. It does not make the decision.

## Not here

- `AGENTS.md`, `.agents/` and `.github/agents/`: `update-agent-skills`.
- Something wrong in the docs that your task does not touch: report it.
