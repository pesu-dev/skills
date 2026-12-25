# Verifying a change

There is no Python test suite. CI proves that files agree with each other, that the code is
formatted, that the frontend compiles and, after a merge, that both images start. **It never runs
the pipeline.** So every change needs evidence you produce yourself, and a report that says what was
not checked.

## What proves what

| You changed                                   | Cheapest evidence                                                                                        | Needs                                     |
| --------------------------------------------- | -------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| A route, status code, header or request model | `ENV=test`, then `curl`                                                                                  | Nothing                                   |
| A pure function in `services/api/app/rag.py`  | Call it on a few `Document` objects you build, from `services/api`                                       | Nothing                                   |
| Stream splitting (`_process_thinking_chunk`)  | Feed it one text cut at every position, and compare the joined output                                    | Nothing                                   |
| The frontend                                  | `npm run typecheck`, `npm test`, `npm run build`, then look at it against `ENV=test`                     | Node 24                                   |
| Prompts, models, retrieval, ranking           | A few real questions before and after (`compare-answers`); `measure-retrieval` for a claim about quality | Read key and `HF_TOKEN`, also with ollama |
| Startup checks                                | Start with the bad value and read the error; start with a good one                                       | Depends on where the check runs           |
| `services/db/scripts/populate_db.py`          | `--dry-run`                                                                                              | A processed dump, any Qdrant key          |
| `services/db/app/app.py`                      | Run it against `ask-pesu-dev`, when asked to                                                             | Read-write key, Reddit credentials        |
| A dependency or a Dockerfile                  | Recompile, then build both images and start them                                                         | Docker                                    |
| A workflow                                    | `uvx --from actionlint-py actionlint`, then run each changed `run:` block in a shell                     | Nothing                                   |

Work down the cost ladder and stop at the first rung that proves the change: no pipeline
(`ENV=test`), then a local ollama (`LLM_MODE=ollama`), then real inference. Real inference spends
the credits of the account that `HF_TOKEN` belongs to. A question to a live Space spends
production's: when those run out, `askpesu` stops answering until they renew.

## Run the path

Code in this repository has more than once looked live and been unable to run: a callback nothing
called, a flag set on a copy of the module the server never used, a workflow trigger that could
never match, a variable read before `.env` was loaded. Reading the code did not show it. For every
new:

- **flag or setting**: change it and see the behaviour change, in the running server;
- **callback or hook**: find its caller, then make it fire;
- **error path**: cause the error, and read what the client receives;
- **workflow trigger or condition**: name the event that matches it, and check the field exists in
  that event;
- **startup check**: start with the value it should refuse.

## Calling a function without the pipeline

`RetrievalAugmentedGenerator` loads models and connects to Qdrant when built. Skip that for a method
that does not need them:

```bash
cd services/api && uv run python - <<'PY'
from langchain_core.documents.base import Document
from app.rag import RetrievalAugmentedGenerator, describe_sources, rank

rag = RetrievalAugmentedGenerator.__new__(RetrievalAugmentedGenerator)
docs = [
    Document(
        page_content=f"TITLE: Fees\nCONTENT: How much?\nCOMMENT TREE: \nreply {n}",
        metadata={"post_id": "p1", "permalink": "https://reddit.com/r/PESU/comments/p1/", "root_comment_score": n},
    )
    for n in (1, 5)
]
print(rag.format_docs(rank(docs)))
print(describe_sources(docs))
PY
```

Keep such scripts out of the repository, and paste what they printed into the PR.

## Reporting

- Give the command and its result, for every check you ran.
- List what you did not run and why: "not run: no Qdrant key", "not run: writes to Qdrant".
- `ENV=test` answers with fixed text. It says nothing about answers, retrieval or prompts.
- "CI is green" is not evidence that an answer changed, or did not.
- Two answers to one question differ between runs. A single before and after proves nothing about
  quality.
