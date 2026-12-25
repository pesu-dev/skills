---
name: review-change
description: Review an ask-pesu diff, your own before a PR or someone else's, against a checklist built from this repository's real mistakes - code that cannot run, broken pairs, stream order, retrieval invariants, stored data, comment style - and verify suspicions by running code. Use before opening any PR and when asked for a review.
---

# Reviewing a change

```bash
git fetch origin
git diff origin/dev...HEAD --stat && git diff origin/dev...HEAD
git status --short
gh pr diff <n> --repo pesu-dev/ask-pesu               # somebody else's
```

Read each changed file in full, and the issue.

## Checklist

**Scope**

- Does it do what the issue asks, and only that?
- Does it contradict a record in `docs/decisions/`, or repeat a row of
  `.agents/pesudev-skills/ask-pesu/docs/settled-questions.md`?

**Can it run?**

- Every new function, callback, flag, key, handler and workflow condition has a caller, a reader or
  an event that matches. Name it.
- Settings are read after `load_dotenv()`, and flags reach the module uvicorn imports.
- `ENV=test` still starts without credentials: `rag` is `None` there.

**The pipeline** (`change-pipeline`), if `services/api/app/rag.py` changed

- The order of the stages, one relevance filter, identity by `_id`, a stable sort.
- Nothing blocks the event loop. New awaits are inside the request's timeout.
- Documents with a missing key or without the layout markers still work.
- One `sources` before the first `token`, and `done` last on every path, errors included.

**API and UI** (`change-api`, `change-frontend`)

- Both sides of the stream, `test_stream()`, the OpenAPI examples and `docs/api.md`.
- Conversations saved by the old version still open.
- No state update per token, no raw HTML.

**Stored data** (`change-ingestion`, `change-collection-contract`)

- Both writers give one thread the same id, text and payload.
- No changed value in `conf/collection.yaml` without a maintainer's decision on the issue.
- Does the PR say that a `services/db` change first runs in production?

**Pairs** (`.agents/pesudev-skills/ask-pesu/docs/contracts.md`)

- Each pair the diff touches, above all those that no check covers.
- No committed copy of a shared file, and `requirements.txt` recompiled with `--group cpu`.

**Cost and safety** (`security-review`)

- What does one request cost now, at most? Any new log line, response field or workflow permission?

**Words** (`.agents/pesudev-skills/ask-pesu/docs/conventions.md`)

- Read every added comment and docs sentence. Flag those that argue for a value, tell history, quote
  a measurement or carry no fact, and suggest the plain version, or deletion.
- Comments next to changed values are still true.
- `docs/` describes the new behaviour.

**Evidence**

- Does the PR show that the change works, and say what was not run?
- For an answer or retrieval claim: before and after, on several questions, beyond noise.

## Verify

For each suspicion, run something: call the function on that input, send that request to `ENV=test`,
start with that setting. Then `run-checks`. A blocking finding needs a failure scenario.

## Report

```markdown
## Verdict
approve | changes required

## Findings (most severe first)
1. [blocking|should-fix|nit] `<file>:<line>`: <problem>. Failure scenario: <input → wrong result>. Fix: <suggestion>.

## Checked and fine
- <area>: <how>
```

Reviewing for a maintainer on GitHub: `review-pull-request`.
