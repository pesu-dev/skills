---
name: fix-bug
description: Fix an ask-pesu bug properly - reproduce it cheaply, find the root cause, make the smallest fix, prove it with the same reproduction, and check for the same mistake elsewhere. Use for wrong responses, crashes, broken UI, stream errors or behaviour that differs from the docs.
---

# Fixing a bug

## 1. Reproduce

Use the cheapest route that shows it (`.agents/pesudev-skills/ask-pesu/docs/verification.md`): a
direct call to the function, then `ENV=test` with `curl` or the page, then the real pipeline. Save
the command and its output: with no test suite, it is your regression test.

If it does not reproduce on `origin/dev`, say what you tried, and stop.

## 2. Find the cause

- Follow the data from where it is wrong back to where it is still right (`navigate-codebase`).
- Read the commit behind the lines: `git log -L <start>,<end>:<file>`. Several odd-looking lines
  prevent a specific failure.
- For a bad answer, find the stage first (`compare-answers`).
- Is the code reached at all? A handler nobody calls, or a condition that never matches, has been
  the cause here more than once.

## 3. Fix it

- Change the cause. Do not widen an `except` or add a fallback to hide the symptom.
- `generate` never raises and always ends with `done`. A new failure becomes an `error` event.
- Fix the other half of any pair in `.agents/pesudev-skills/ask-pesu/docs/contracts.md`.
- Look for the same mistake elsewhere (`git grep`). Fix it if it is the same bug, and report it if
  it is another.
- A bug in stored data (text, payload, ids) is only fixed for new threads until a backfill. Say so.

## 4. Prove it

Run the reproduction again and show both outputs. Try the inputs next to it: empty, missing,
longest, with and without history, normal and thinking mode. Then `run-checks`.

## 5. Finish

If `docs/` described the wrong behaviour, correct it (`update-docs`). If the bug is in
`.agents/pesudev-skills/ask-pesu/docs/known-issues.md`, say in the PR that its line can go. The
commit is `fix: <what is now right>`, and its body gives the cause and who it affected.
