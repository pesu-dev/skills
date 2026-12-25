---
name: measure-retrieval
description: Measure whether an ask-pesu retrieval change brings the right threads to the model, on the 42 labelled questions, with cached phrasings, a stage-by-stage loss count and a noise check - and run layout or embedding experiments in scratch collections without harming shared ones. Use before claiming that retrieval, reranking or ranking got better.
---

# Measuring retrieval

The number that matters is **how many labelled questions have their answering thread among the
documents sent to the model**. Rank matters less: the model reads all of them.

## The labelled questions

42 questions, 26 in plain English and 16 in campus vocabulary, each with the post that answers it.
The script that holds them was removed from the repository, and its commit is reachable through an
old pull request:

```bash
git fetch origin refs/pull/87/head
git show 'd6bfed9^:services/api/scripts/eval_retrieval.py' > <scratch>/eval_retrieval.py
```

Do not commit it. pesu-dev/ask-pesu#131 asks for a proper one in the repository.

## Measure

`reach.py`, next to this file, runs the pipeline's own stages. It needs `.env` with a read-only key
and `HF_TOKEN`. The primary model writes each question's phrasings once, into the cache. After that,
no run calls a model, and every run searches the same strings.

```bash
cd services/api && export PYTHONPATH="$PWD"
reach=../../.agents/skills/measure-retrieval/reach.py
uv run python $reach --questions <scratch>/eval_retrieval.py --phrasings <scratch>/phrasings.json \
  --out <scratch>/before.json
# make the change, or pass --config <edited copy>
uv run python $reach --questions <scratch>/eval_retrieval.py --phrasings <scratch>/phrasings.json \
  --out <scratch>/after.json --compare <scratch>/before.json
```

It prints the stage at which each missing thread was lost: `search`, `cutoff` or `top_n`. It then
lists the questions gained and lost.

- Always measure `before` yourself, on the same day and collection. Results in old issues came from
  another corpus.
- `ask-pesu-prod` grows while you measure. For a long comparison, use a collection nobody writes to.
- Changing `multi_query_prompt` or the primary model? The phrasings are what you are testing: use a
  new cache file for each side, and repeat with several.
- The questions have no history, so this does not measure the rewrite. Use `compare-answers`.

## What counts

- **One question more or less is noise.** With 42 questions, a change needs about six gained and
  none lost before chance is an unlikely explanation.
- Trying many variants and reporting the best overstates it. Say how many you tried.
- Look at which questions moved, and why. One gained for a clear reason says more than the total.
- Several threads can answer a question, so a miss is not always a failure. Read what was sent.

"No difference that can be shown" is a result. Report it.

## Experiments that need their own collection

For another embedding model or document layout. Creating a collection needs a key and a maintainer's
agreement: the cluster is shared, and its memory is limited.

1. Name it for the experiment, never like the two real ones. Set `QDRANT_COLLECTION` for that
   command only, not in `.env`.
1. Create it and build it from a dump, one at a time. `run-backfill` has both commands.
1. **Wait before measuring hybrid.** Qdrant goes on building the sparse index after the upload
   finishes, and results change until it is done. Repeat the measurement until it stops moving.
1. Measure today's design in a collection built from the same dump, not against production.
1. Save results outside any temporary folder, then ask the maintainer to drop the collection, or
   drop it yourself if you created it. Check the name first.

## Running long jobs

- Write output to a file, and read the file. Piping a job into `head` ends it when `head` exits.
- Stop a job by its process id. `pkill -f <pattern>` also matches the shell that runs it.

## Report

The commit and settings of both sides, the collection, both totals, the questions gained and lost,
what the change costs, and the verdict. Put the numbers in the issue or PR, not in the code or
`docs/`. A conclusion that settles a question belongs in a record in `docs/decisions/`
(`update-docs`).
