---
name: setup-environment
description: Get a working ask-pesu checkout - clone with the skills submodule, uv sync, .env, Node, hooks and remotes - and repair a broken one (fork remotes, empty submodule, wrong torch build, conflicting contract copies). Use the first time in a clone, or when a command fails for reasons unrelated to your change.
---

# Setting up ask-pesu

## 1. Clone

```bash
git clone --recurse-submodules https://github.com/pesu-dev/ask-pesu.git && cd ask-pesu
# already cloned: git submodule update --init
```

You need [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 itself) and, for the frontend,
Node.js 24.

## 2. Install

```bash
uv sync --extra api --extra db
uv run pre-commit install
cd services/api/frontend && npm ci        # frontend work only
```

Both extras, always. With one, the other service's imports and some checks fail. Never
`pip install`, and never install `requirements.txt` locally.

## 3. Configure

Frontend and API-surface work needs no credentials: run the api with `ENV=test`. For anything else,
`cp .env.example .env` and ask the human to fill it in. Values are **unquoted**.

| To do this            | You need                                                                                         |
| --------------------- | ------------------------------------------------------------------------------------------------ |
| Run the pipeline      | `QDRANT_URL`, a read-only `QDRANT_API_KEY`, `QDRANT_COLLECTION=ask-pesu-prod`, `HF_TOKEN` (Read) |
| Do so with no credits | The same, plus `LLM_MODE=ollama` and the `OLLAMA_*` variables (`docs/development.md`)            |
| Run the listener      | A read-write key to `ask-pesu-dev` from a codeowner, and Reddit credentials                      |

Never read or print `.env`. To see which variables are set:
`grep -oE '^[A-Z_]+=.' .env | cut -d= -f1`.

## 4. Check it works

```bash
uv run pre-commit run --all-files
uv run python scripts/check_duplication.py
(cd services/api && ENV=test uv run python -m app.app)      # then: curl localhost:7860/health
```

## Repairs

| Symptom                                                        | Fix                                                                                                            |
| -------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `origin` is a fork                                             | "A clone of a fork" in `docs/development.md`                                                                   |
| `AGENTS.md` or `.agents/skills` is a broken link               | `git submodule update --init`                                                                                  |
| `ModuleNotFoundError: No module named 'app'`, or the wrong one | Run from `services/api` or `services/db`, not from the root                                                    |
| `praw`, `anytree` or `fastembed` is missing                    | `uv sync --extra api --extra db`                                                                               |
| `Conflicting contracts: ...`                                   | An old Docker build left a copy. Refresh or delete the ignored `services/<name>/conf/collection.yaml` it names |
| `KeyError: 'HF_TOKEN'` at startup                              | Set it, or use `ENV=test`. Ollama mode needs it too                                                            |
| A 403 from Qdrant                                              | The key is scoped to another collection than `QDRANT_COLLECTION`                                               |
| Embedding runs on the CPU on a GPU machine                     | A plain `uv run` put the CPU torch back (`run-backfill`)                                                       |
| `vitest` or `vite` is not found                                | `npm ci` in `services/api/frontend`                                                                            |
| Every file shows as modified, with no content change           | File modes, from another file system: `git config core.fileMode false`. Do not commit them                     |
