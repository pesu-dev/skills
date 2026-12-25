# Things that must agree

The repository has several pairs of places that must match and cannot share code: a subtree split
ships only `services/<name>/`, the frontend is TypeScript, and a Space reads its README's
frontmatter before any code runs. Change every side in one PR.

## Checked by `scripts/check_duplication.py`

| Pair                                                                 | When you change it                                           |
| -------------------------------------------------------------------- | ------------------------------------------------------------ |
| `services/api/app/contract.py` and `services/db/app/contract.py`     | Make the same logic change in both; only messages may differ |
| Both writers' payload keys and `conf/collection.yaml`                | See `change-collection-contract`; a new key means a backfill |
| Each service README's `models:` and `preload_from_hub:`              | Follow the contracted embedding model                        |
| `AskStreamEventModel` and `StreamEvent` in `api.ts`                  | See `change-api`                                             |
| `rev` in `.pre-commit-config.yaml` and `ruff==` in `pyproject.toml`  | Bump both together                                           |
| Every `rag.*` key `rag.py` reads and `services/api/conf/config.yaml` | Change both; `rag.llm` and `rag.prompts` are not checked     |

`contract.yaml` in CI checks more: that `requirements.txt` matches `pyproject.toml`, that each
shared file is tracked once, and that each Space's tree has every file it needs.

## Checked by nothing

A mistake here passes CI, and most of them fail silently.

| Pair                                                                                    | What breaks                                                                                                                                                                                                                                                          |
| --------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The `TITLE:` / `CONTENT:` / `COMMENT TREE:` text                                        | Written in `index_comment` and `documents_in`; parsed by `describe_sources`, `_without_body` and `format_docs`. A changed marker loses titles, snippets and grouping, and fills the reranker with the post body. Stored documents keep the old text until a backfill |
| `render_tree` and what each writer feeds it                                             | The same thread embeds differently depending on who wrote it (pesu-dev/ask-pesu#123)                                                                                                                                                                                 |
| `test_stream()` and the real stream                                                     | `ENV=test` stops exercising what the frontend receives                                                                                                                                                                                                               |
| `_heading` and `system_prompt`                                                          | The prompt explains a `(posted <Month Year>)` heading that is not there                                                                                                                                                                                              |
| `THINK_START` / `THINK_END` and `services/api/app/local_llm.py`                         | Reasoning leaks into the answer under ollama                                                                                                                                                                                                                         |
| Prompt placeholders (`{question}`, `{context}`, `{input}`, `{chat_history}`, `{count}`) | A renamed one raises `KeyError` on the first request. A removed one drops its text from the prompt, and nothing reports it                                                                                                                                           |
| Proxied paths in `services/api/frontend/vite.config.ts` and the routes                  | A new route works in production and fails in `npm run dev`                                                                                                                                                                                                           |
| `docs/configuration.md`, `.env.example` and the code                                    | Someone sets a variable nothing reads                                                                                                                                                                                                                                |
| The file list in `.github/actions/deploy-space/action.yml` and in `contract.yaml`       | CI checks a tree the deploy does not ship                                                                                                                                                                                                                            |

## What a re-index costs

Changing the embedding model, the vector size, the sparse model or the document text makes the
stored points wrong. Nothing fixes them but a backfill of the whole corpus on a GPU, into a new
collection, followed by pointing three Spaces at it. A new payload key needs one too: the writer
rejects a payload that lacks it, and a reader that needs it finds nothing on old points. Only a
maintainer decides that.
