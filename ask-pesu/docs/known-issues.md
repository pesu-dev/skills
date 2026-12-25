# Known issues

Things that look wrong because they are. Do not copy them, trust them or fix them on the side: each
belongs to its issue. When one is fixed, delete its line here (`update-agent-skills`).

## In the code

- `error` events carry the raw exception text (pesu-dev/ask-pesu#121).
- The rewrite prompt receives the history as the printed form of Python objects
  (pesu-dev/ask-pesu#119).
- The sentences of the title prompt in `shorten_query` run together without spaces
  (pesu-dev/ask-pesu#117).
- `extractSources` in `services/api/frontend/src/lib/api.ts` has a broken pattern, so it finds no
  links in a trailing source list (pesu-dev/ask-pesu#118).
- A single turn of `history` has no length limit; only the number of turns has
  (pesu-dev/ask-pesu#122).
- The listener and the backfill render the same thread slightly differently (pesu-dev/ask-pesu#123).
- `services/db/scripts/populate_db.py` imports `tqdm`, which `pyproject.toml` does not declare. It
  arrives through other packages (pesu-dev/ask-pesu#120).
- `useQuota` in `services/api/frontend/src/hooks/use-quota.ts` has no caller
  (pesu-dev/ask-pesu#124).
- Conversation ids come from `Math.random()` (pesu-dev/ask-pesu#200).
- Many of the components in `services/api/frontend/src/components/ui/` are unused
  (pesu-dev/ask-pesu#204).
- `npm run lint` reports errors on `dev`, and `services/api/frontend/src/test/example.test.ts` is a
  placeholder. A passing `npm test` therefore proves nothing about the frontend.

## In comments and docs

- `conf/collection.yaml` says `services/api` reads only the dense vector. It reads both
  (pesu-dev/ask-pesu#116).
- `services/db/README.md` says comments missed while the service is down are not picked up. The
  startup catch-up reads the last `CATCH_UP_COMMENTS`. Only older ones are missed.
- `services/api/conf/config.yaml` says there are three prompts. There are four.
- The end of `services/api/Dockerfile` calls the caches world-writable. They belong to uid 1000.
