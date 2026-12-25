---
name: change-collection-contract
description: Change what ask-pesu stores in Qdrant - the embedding model, vector size or names, the sparse model, payload keys, point ids or the TITLE/CONTENT/COMMENT TREE text - and plan the re-index and cut-over it needs. Use before touching a value in conf/collection.yaml or how a document is rendered. A maintainer decides first.
---

# Changing the collection contract

`docs/collection-contract.md` describes the contract. Editing a **comment** in
`conf/collection.yaml` is an ordinary docs change. Anything else here changes stored data, and there
is one production collection that answers every question. **Get a maintainer's agreement on the
issue before you write code.**

## What each change needs

| Change                                  | Existing points       | Needs                                                            |
| --------------------------------------- | --------------------- | ---------------------------------------------------------------- |
| Embedding model, size, distance         | Unusable              | A new collection, a full backfill, a cut-over                    |
| Sparse model or modifier                | Unusable for keywords | The same                                                         |
| A vector's name                         | Unreadable            | The same                                                         |
| The document text or `render_tree`      | Old text stays        | A backfill, and readers that understand both until it is done    |
| A new payload key the api does not need | Lack the key          | Both writers in step                                             |
| A new payload key the api needs         | Lack the key          | A backfill before the api relies on it                           |
| Removing a payload key                  | Keep the key          | Nothing, once the api no longer reads it                         |
| `convert_to_uuid`                       | Orphaned              | Do not. Every thread would be stored twice                       |
| A payload index                         | Unaffected            | Added in Qdrant by a maintainer. A filter without one is refused |

## Steps

1. Read `docs/decisions/0005-document-layout.md` and
   `docs/decisions/0002-no-corpus-derived-configuration.md`.
1. Show that it helps before asking for a re-index: build a scratch collection from a sample, and
   use `measure-retrieval`.
1. Change every side in one PR:
   - `conf/collection.yaml`, the only copy;
   - `metadata` in `index_comment`, in `services/db/app/app.py`;
   - `payload` in `documents_in`, in `services/db/scripts/populate_db.py`;
   - `services/api/app/contract.py` and `services/db/app/contract.py`, if the shape of the file
     changes;
   - `REQUIRED_METADATA` and the readers in `services/api/app/rag.py`;
   - `models:` and `preload_from_hub:` in both service READMEs, for a new embedding model;
   - `docs/collection-contract.md` and `docs/ingestion.md`.
1. Run `uv run python scripts/check_duplication.py`, and `populate_db.py --dry-run` against a
   collection of the new shape. `ask-pesu-dev` works while the vectors stay as they are; after a
   change to them it is refused.
1. Write the cut-over in the PR.

## The cut-over

A maintainer runs it. The order matters, because each service refuses a collection that does not
match its own copy of the contract:

1. Create the new collection from the new contract, and backfill it on a GPU. `run-backfill` has
   both commands.
1. Point a local api at it, and compare answers.
1. Deploy to production, and change `QDRANT_COLLECTION` on the three Spaces at the same time. A
   merge to `dev` deploys `askpesu-dev` at once, so that Space stops starting until its variable is
   changed.
1. Check that `askpesu-db` writes and both api Spaces answer.
1. Keep the old collection until the new one has been right for some days: it is the rollback.

Threads posted between the dump and the cut-over are in the old collection only. The startup
catch-up covers the last `CATCH_UP_COMMENTS`; say how the rest get in.
