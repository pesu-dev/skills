---
name: add-configuration
description: Add, change or remove an ask-pesu setting - an environment variable or a rag.* key in services/api/conf/config.yaml - with its startup check, documentation and deployment notes. Use whenever a value should be tunable, or a secret or switch is needed.
---

# Adding or changing a setting

## Where it goes

| The value                                                   | Belongs in                                            |
| ----------------------------------------------------------- | ----------------------------------------------------- |
| Is secret, or differs between environments                  | An environment variable                               |
| Tunes prompts, models, retrieval, limits or display         | `rag.*` in `services/api/conf/config.yaml`            |
| Would make stored vectors or payloads unreadable if changed | `conf/collection.yaml` (`change-collection-contract`) |
| Never needs to change without a code change                 | A named constant next to the code                     |

A setting nobody will change is one more thing to understand: prefer the constant. And no value may
come from statistics of the corpus (`docs/decisions/0002-no-corpus-derived-configuration.md`).

## A `rag.*` key

1. Add it to `services/api/conf/config.yaml`. The comment says what it does, its unit and what it
   costs. If nobody measured it: `NOT MEASURED. <value> is a guess.` Do not argue for the value.
1. Read it through its block (`self.rerank_cfg["..."]`), with no default in the code:
   `check_duplication.py` fails on a key that is read but missing, or defined but never read. It
   does not look at `rag.llm` and `rag.prompts`.
1. Would a wrong value fail silently? Refuse it in `_validate_bounds` or `_validate_config`, and
   name the key and the allowed values in the message. Exclude booleans when you check for a number.
1. Removing or renaming a block? Add the old name to the list in `_validate_config` that explains
   where it went.
1. Add it to `docs/configuration.md`, and to `docs/pipeline.md` if a stage depends on it.

## An environment variable

1. Read it after `load_dotenv()`, when it is needed. A required one has no default, and stops
   startup with a message that names it.
1. Does the value come from a command-line flag? uvicorn imports the app afresh, so pass it through
   the environment, as `ASKPESU_CONFIG_PATH` is.
1. Add it to `.env.example` (unquoted, with where to get it; optional ones commented out) and to the
   table in `docs/configuration.md`.
1. If `docker.yaml` starts a container that needs it, add it there.
1. **Say in the PR which Spaces need it, before the merge.** A merge to `dev` deploys `askpesu-dev`
   at once, and a missing required variable stops it. A maintainer sets it.

## Changing a value

Read the comment above it, and what records say about it (`docs/decisions/`, `git log -S`). Change
the value, then make sure that the comment is still true, without adding why the new one is better.
Retrieval and prompt settings also need `compare-answers`.

## Verify

Start with the new value and see the effect. Start with a value it should refuse, and read the
message. Checks inside `_validate_config` need a pipeline that starts, or a direct call on an object
made with `__new__` (`.agents/pesudev-skills/ask-pesu/docs/verification.md`). Then `run-checks`.
