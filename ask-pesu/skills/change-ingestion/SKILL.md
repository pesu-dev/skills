---
name: change-ingestion
description: Change how ask-pesu gets Reddit threads into Qdrant - the listener, startup catch-up, thread rendering, AutoModerator filtering, write failures and /health in services/db, or the backfill scripts and notebook - knowing it first runs in production. Use for any edit under services/db or notebooks.
---

# Changing ingestion

`docs/ingestion.md` describes both writers. **There is no staging for this service.** After a merge
to `dev`, CI starts the container once against `ask-pesu-dev` and waits for `/health`, nothing more.
The next production deploy is the first real run, and it writes to the collection every answer comes
from.

## What must stay true

1. **The two writers store the same thing.** The listener (`index_comment`) and the backfill
   (`documents_in`, `services/db/scripts/generate_processed_data.py`) must give one thread the same
   id, text and payload. They already differ slightly (pesu-dev/ask-pesu#123). Do not widen it.
1. **One root comment, one point.** `convert_to_uuid` on the root comment's id makes a rewrite an
   overwrite.
1. **Every payload goes through `validate_payload`** before a write.
1. **A contract violation stops the listener and shows on `/health`.** Any other error is logged,
   and the stream is opened again.
1. **`/` answers 200 even when the listener has stopped.** The platform restarts a Space whose `/`
   fails, and a restart loses comments.
1. **Startup proves the credentials** with a read. praw connects lazily, so without that a bad key
   would fail for ever on a background thread.
1. **praw is synchronous.** Keep it on the listener's thread or in `asyncio.to_thread`.
1. **A retry must be able to succeed.** One that cannot is a loop that looks healthy.

`parent()` and `refresh()` each cost a Reddit request. Count what a change adds per comment, and for
the catch-up multiply it by `CATCH_UP_COMMENTS`.

## Verify without writing

Run these from `services/db`. Importing `app.app` needs `QDRANT_COLLECTION` set to any name, and
connects to nothing.

- Rendering and ids: call `render_tree`, `convert_to_uuid` and `clean_comment` on nodes you build.
- `index_comment` with stand-ins: give it `types.SimpleNamespace` objects, with a `refresh` that
  does nothing on the root. Replace `update_chunk`, and compare the text and payload it receives
  with what `documents_in` makes of the same thread.
- Write failures: set `vector_store` to an object whose `add_texts` raises, call `update_chunk` five
  times, and `await health()`. It must answer 503.
- The backfill: `generate_processed_data.py` on a few lines of a dump, then
  `populate_db.py --dry-run`, which connects to Qdrant but writes nothing.
- The notebook: it must still run from its first cell. Clear its outputs.

## Verify by writing

Only when asked, and only to `ask-pesu-dev` (`run-locally`, "The listener"). Watch the log for the
catch-up's count, then for an `Updated chunk` line when someone comments.

## In the PR

- Say that the change **first runs in production**, what to watch in the `askpesu-db` logs, and what
  a bad write would look like.
- Say whether stored threads need a backfill to match.
- A CODEOWNER for `services/db/app/` and `services/db/scripts/` has to review it.
