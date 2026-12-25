---
name: refactor
description: Restructure ask-pesu code without changing behaviour - extract, move, rename, simplify, remove dead code - and prove equivalence by comparing outputs before and after, because there is no Python test suite. Use when the goal is code quality rather than new behaviour.
---

# Refactoring safely

A refactor changes nothing anyone can observe: not an event, a status, a message, a prompt, an
order, a stored byte or a startup check.

## Before

Record what you will compare against, for the code you are about to move:

- pure functions in `services/api/app/rag.py`: a script outside the repository that prints their
  output for ordinary and awkward inputs;
- routes: the OpenAPI schema and the canned stream:

```bash
cd services/api
ENV=test uv run python -c "import json; from app.app import app; print(json.dumps(app.openapi(), sort_keys=True, indent=1))" > <scratch>/openapi-before.json
```

- anything in the pipeline: `rag.retrieve(...)`'s documents for a few questions (`compare-answers`).
  Compare documents, not answers: the model's text differs on every run;
- thread rendering or ids in `services/db/app/utils.py`: exact output. A changed byte changes the
  embedding, and a changed id duplicates every thread.

## During

- Small commits, each leaving `run-checks` green.
- Keep names that something else refers to by text: `check_duplication.py` finds `metadata`,
  `payload` and `StreamEvent` by name, uvicorn imports `app.app:app`, and prompts name their
  placeholders. Search the docs too.
- Change the two `contract.py` files together. Do not merge them: each service ships alone.
- Keep imports of torch and sentence-transformers inside `__init__`.
- Before deleting something unused, search for its name everywhere, `.github/` and notebooks
  included.
- Found a bug? Report it. It is a separate `fix:`.

## After

Produce the same outputs again and `diff` them. The diff must be empty, and the PR says what was
compared.
