---
name: change-pipeline
description: Change how ask-pesu turns a question into an answer - rewrite, expansion, search, deduplication, reranking, selection, ranking, context formatting, thinking-mode splitting, streaming - in services/api/app/rag.py, without breaking the order of the stages or the stream. Use for any edit to that file other than prompt text.
---

# Changing the pipeline

Read `docs/pipeline.md` and, for the stage you touch, its record in `docs/decisions/`. Then check
`.agents/pesudev-skills/ask-pesu/docs/settled-questions.md`: most obvious improvements have been
tried.

## What must stay true

1. **Order:** rewrite, expand, search, deduplicate, rerank, cut to `top_n`, rank, generate. Before
   reranking, duplicates would be scored twice; before the cut, upvotes would override relevance.
1. **One relevance filter:** `rerank.score_threshold`. Nothing else drops a document for being a
   poor match.
1. **Identity is `metadata["_id"]`.** `ScoredRetriever` writes a different `_score` per phrasing, so
   comparing whole documents finds no duplicates.
1. **`rank` is a stable sort** on the raw `root_comment_score`. Ties keep relevance order, and most
   documents tie.
1. **Reranking stays off the event loop** and behind `_rerank_gate`.
1. **Text that does not have the expected layout still works.** `describe_sources`, `_without_body`
   and `format_docs` pass it through.
1. **`generate` never raises.** `sources` comes once, before the first `token`, even when empty.
   Failures become `error` events, and `done` is last on every path.
1. **Retrieval uses `llm_primary`** in both modes.
1. **The whole request runs inside `asyncio.timeout(limits.timeout_seconds)`.** Put new awaits
   inside it.

## Steps

1. Name the stage at fault, with evidence (`compare-answers`, "Look at each stage").
1. Record its output today.
1. Change that stage only. A tunable value is a `rag.*` key (`add-configuration`), with a startup
   check in `_validate_config` or `_validate_bounds` if a bad one would fail silently.
1. Run the changed function directly, with awkward input: no documents, one, missing metadata, a
   score of `None`, a document without `COMMENT TREE:`.
1. Changed `_process_thinking_chunk` or `_flush_pending`? Cut a sample at every position, and
   include a stream that never opens the tag, one that never closes it, and one with no answer.
1. Run the pipeline and `compare-answers`. If you claim better retrieval, `measure-retrieval`.
1. Update `docs/pipeline.md` and the module docstring's list of stages if they changed.

## Cost

| Change                            | Pays with                                                                  |
| --------------------------------- | -------------------------------------------------------------------------- |
| Another LLM call                  | Production's credits, and a wait before the first token, on every question |
| Larger `k` or `query_expansions`  | Cross-encoder time on the Space's two cores, before the first token        |
| Larger `top_n`, or longer context | Prompt tokens, and room in a local model's `OLLAMA_NUM_CTX`                |
| Larger `rerank.concurrency`       | Slower for everyone, unless the Space has cores to spare                   |

State the cost in the PR. Say it in words in the code, and leave the numbers in the PR.

## Needs a maintainer first

A second model or service, a new collection or payload filter (the cluster refuses a filter on a
field without an index), anything that contradicts a decision record, and anything that changes what
is stored (`change-collection-contract`).
