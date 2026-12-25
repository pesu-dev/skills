---
name: change-api
description: Change ask-pesu's HTTP surface - add or change a route, a request or response field, a stream event, a status code, or how quota cooldowns are reported - on both the server and the React client. Use for anything a caller of /ask, /rewriteQuery, /health or /quota can see.
---

# Changing the API

`docs/api.md` is the contract for people; the models in `services/api/app/models/` are the contract
for code.

## What counts as breaking

The frontend ships with the api, but old pages stay open in browsers, and others may call the public
endpoints.

| Safe                                                      | Breaking: a maintainer decides                                       |
| --------------------------------------------------------- | -------------------------------------------------------------------- |
| A new optional request field with a default               | A new required field, or a renamed, removed or retyped one           |
| A new response field, or a field on an existing event     | An event that no longer ends with `done`, or `sources` after `token` |
| A new event type, if a client that ignores it still works | Moving text from `token` to another type                             |
| A stricter bound that no real request reaches             | A bound that the UI itself can exceed                                |

## A field

1. Add it to the model with `Field(...)`, a description and a bound. Request models are strict.
1. Use it in `services/api/app/app.py` or pass it into `generate`.
1. Update the examples in `services/api/app/docs/`, the types in
   `services/api/frontend/src/lib/api.ts`, and `docs/api.md`.
1. Give `test_stream()` a realistic value, so that `ENV=test` still has the real shape.

## A stream event

Five places, in one commit:

1. the `type` literal and any new fields of `AskStreamEventModel` in
   `services/api/app/models/response/ask.py`;
1. where it is emitted, in `services/api/app/rag.py`, as one JSON object and a newline;
1. the `StreamEvent` union in `services/api/frontend/src/lib/api.ts`, and its handling in
   `services/api/frontend/src/pages/Index.tsx`;
1. `test_stream()` in `services/api/app/app.py`;
1. the table in `docs/api.md`, and the description in `services/api/app/docs/ask.py`.

`check_duplication.py` compares the first and the third. `askStream` merges runs of `token` events
and treats any other type as a boundary, so an event sent between tokens causes more renders.

## A route

1. Write the handler with a docstring, `response_model`, `tags` and `responses`, and its examples in
   `services/api/app/docs/`, exported from that package.
1. **Register it above the loop at the end of `services/api/app/app.py`** that serves the frontend's
   files.
1. Make it answer in its real shape under `ENV=test`, where `rag` is `None`.
1. Calls an LLM? Check the model's cooldown first, and record a refusal with `quota_refusal` and
   `disable`, as `rewrite_query` does. Otherwise it hammers a provider that is refusing us.
1. Add its path to `server.proxy` in `services/api/frontend/vite.config.ts` if the UI calls it.
1. Update the table in `docs/api.md`.

The endpoints are public. A new route that costs something needs a bound
(`.agents/pesudev-skills/ask-pesu/docs/security.md`), and operational data does not belong on one.

## Errors

- Before streaming starts, use a status code: 422 from validation, 429 through `QuotaExceededError`,
  500 with the generic message.
- After it starts, only an `error` event is possible.
- Never put exception text in a new message.

## Verify

```bash
cd services/api && ENV=test uv run python -m app.app       # background it
curl -s localhost:7860/openapi.json | python3 -m json.tool > /dev/null && echo "schema ok"
curl -sN localhost:7860/ask -H 'Content-Type: application/json' -d '{"query": "hi"}' | tail -1
curl -s -o /dev/null -w '%{http_code}\n' localhost:7860/ask -H 'Content-Type: application/json' -d '{"query": 1}'
```

They print `schema ok`, `{"type": "done"}` and 422. Send your own field too, with a good and a bad
value. Then `run-checks`, the frontend's included.
