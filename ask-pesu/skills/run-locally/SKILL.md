---
name: run-locally
description: Run ask-pesu's api, frontend, listener or Docker images on your machine and try them - canned answers with ENV=test, a local ollama, or the real pipeline - with the request to send and the output to expect. Use to see a change work or to reproduce a report.
---

# Running ask-pesu locally

Take the first mode that shows what you need.

| Mode          | Shows                                                   | Needs                                         | Costs                          |
| ------------- | ------------------------------------------------------- | --------------------------------------------- | ------------------------------ |
| `ENV=test`    | Routes, validation, the stream's shape, the UI          | Nothing                                       | Nothing                        |
| Local ollama  | The whole pipeline, with a quantised copy of the models | `.env` with a read key and `HF_TOKEN`, ollama | Time                           |
| Real pipeline | What production answers                                 | `.env` with a read key and `HF_TOKEN`         | The credits of that `HF_TOKEN` |

## The api

```bash
cd services/api
ENV=test uv run python -m app.app --port 7860       # background it, and note its process id
curl -s localhost:7860/health
curl -sN localhost:7860/ask -H 'Content-Type: application/json' -d '{"query": "How is SGPA calculated?"}'
```

`ENV=test` prints one `sources` event, three `step`, several `token` and one `done`, whatever you
ask. `/` answers 503 until the frontend is built. `/docs` has Swagger.

- For the other modes, drop `ENV=test` and check `.env` first. A prefix on the command line beats
  `.env`. Startup downloads the embedding model and the reranker the first time.
- A follow-up: add `"history": [{"query": "How is CSE at RR?", "answer": "..."}]`. Thinking mode:
  add `"thinking": true`. Models are strict, so `"true"` is a 422.
- `--debug` reloads on change and logs at DEBUG. `--config <path>` tries another
  `services/api/conf/config.yaml` without editing it.
- Ollama: "Answering from a local ollama" in `docs/development.md` has the variables and tags.

## The frontend

With the api running on 7860:

```bash
cd services/api/frontend && npm run dev             # http://localhost:8080
```

Look at a new question, a follow-up, "Think longer", a stopped answer, the sources, both themes and
a narrow window. To check what production serves, `npm run build`, restart the api and open its `/`.

## The listener

**It writes.** Run it only when asked, with a read-write key to `ask-pesu-dev`:

```bash
grep '^QDRANT_COLLECTION=' .env                     # must print ask-pesu-dev
cd services/db && uv run python -m app.app
```

It re-indexes the threads behind the last 100 comments, then waits for new ones. It uses port 7860
too, so stop the api first. `/health` turns to 503 when writes keep failing. Stop it when you are
done.

## Docker

For dependency, Dockerfile or startup changes. The build needs two files copied in; both copies are
ignored by git:

```bash
svc=api                                             # or db
mkdir -p services/$svc/conf
cp conf/collection.yaml services/$svc/conf/ && cp requirements.txt services/$svc/
docker build services/$svc --tag ask-pesu-$svc
docker run --rm -p 7860:7860 -e ENV=test ask-pesu-api     # the api, with no credentials
rm services/$svc/conf/collection.yaml services/$svc/requirements.txt
```

Remove the copies: a stale contract stops both services from starting.

## Afterwards

Stop what you started, by its process id. In the report, give the mode, the request and what came
back, and name the modes you did not run.
