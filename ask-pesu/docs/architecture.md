# Architecture notes for agents

The repository's own docs describe the system: `docs/architecture.md`, `docs/pipeline.md`,
`docs/ingestion.md`, `docs/collection-contract.md`, `docs/api.md`, `docs/frontend.md` and
`docs/failure-handling.md`. Read the one for your area first. This file holds what an agent tends to
get wrong after reading them.

## One request to `/ask`, by function

| Step                       | Where                                                                                             |
| -------------------------- | ------------------------------------------------------------------------------------------------- |
| Validate, check cooldown   | `AskRequestModel` in `services/api/app/models/request/ask.py`, `ask` in `services/api/app/app.py` |
| Trim and pair the history  | `generate` in `services/api/app/rag.py`                                                           |
| Rewrite, with history only | `search_query_for`, then `preserve_acronyms`                                                      |
| Expand and search          | `MultiQueryRetriever` over `ScoredRetriever`                                                      |
| Deduplicate                | `deduplicate`, on `metadata["_id"]`                                                               |
| Filter by relevance        | `rerank`, scoring `_without_body(...)` in a worker thread behind `_rerank_gate`                   |
| Select and order           | `docs[:top_n]` in `retrieve`, then `rank`                                                         |
| Report sources             | `describe_sources`, one `sources` event                                                           |
| Build the context          | `format_docs`, with `_heading` above each post                                                    |
| Stream the answer          | `_process_thinking_chunk` and `_flush_pending` in thinking mode, plain `token` events otherwise   |

## Easy to get wrong

- **Two packages are called `app`.** `services/api/app` and `services/db/app` can never be imported
  in one process. Run each service, and any script that imports it, from its own directory.
- **`uvicorn.run("app.app:app")` imports the module a second time.** Anything `main()` sets on the
  first copy never reaches the server. That is why `--config` travels through `ASKPESU_CONFIG_PATH`;
  a new flag that affects the running app needs the environment too.
- **`load_dotenv()` runs at the top of the module**, before anything reads the environment. Code
  that reads a variable at import and is placed above it works on a Space, where the variables are
  real, and fails from a `.env`.
- **The two LLM roles differ.** `llm_primary` does the rewrite, the expansion and the title in both
  modes, and the answer in normal mode. `llm_thinking` only writes the answer in thinking mode. A
  change to the primary model therefore changes retrieval too.
- **The rewrite and the answer see different histories.** The rewrite gets up to
  `limits.history_turns` turns; the answer gets the last `history.answer_turns` complete ones.
- **The reranker scores the search query**: the rewritten one when there is history, otherwise the
  question as asked. It never sees the post body. The answer prompt always gets the question as
  asked and the whole document.
- **A hybrid score is a rank artefact.** `_score` is a cosine only under `dense`. Never threshold,
  compare or show it under `hybrid`. After `rerank`, `_score` holds the cross-encoder's score.
- **`score` is the post's, `root_comment_score` is the answer's.** The same goes for the two
  `author` keys, and `created_utc` is the post's date, not the reply's.
- **`permalink`, not `url`.** For a link post, `url` is an external article.
- **Importing `app.rag` takes seconds, not milliseconds.** `rag.py` imports torch inside `__init__`,
  but `langchain_classic` loads it anyway. No model is loaded and nothing connects until the
  pipeline is built.
- **Cooldowns live in process memory.** A restart clears them, and nothing else does.

## Startup is the safety check

Both services refuse to start on a configuration they cannot serve correctly: `_validate_config` and
`_validate_bounds` in `services/api/app/rag.py`, `validate_collection` and `validate_embedding` in
each `contract.py`, `require_models` in `services/api/app/local_llm.py`, and `probe_reddit` in
`services/db/app/app.py`. When you add a setting that can fail silently, add its check there, with a
message that names what to change. The listener's one runtime check is `validate_payload`, which
stops it for good.
