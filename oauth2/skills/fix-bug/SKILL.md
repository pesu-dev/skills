---
name: fix-bug
description: Fix a PESU OAuth2 bug properly - reproduce it, write a test that fails because of it, find the root cause, make the smallest fix, and look for the same mistake on the other paths. Use for wrong answers, crashes, broken pages, failed sign-ins or behaviour that differs from the spec or the docs.
---

# Fixing a bug

## 1. Reproduce

Use the cheapest route that shows it: a unit test on the function, a request to a local server
(`run-locally`), an integration test for anything about MongoDB or two requests at once, the page
itself (`test-in-browser`).

If it does not reproduce on `origin/main`, say what you tried, and stop. If only production shows
it, start with `diagnose-production`.

If it turns out to be a vulnerability, stop and tell the human privately. A public branch, commit or
pull request would describe it.

## 2. Write the test

It fails now, for the reason in the report, and its name says what should be true. Keep it at the
lowest level that shows the bug, but not lower: a mock of MongoDB cannot show a race.

## 3. Find the cause

- Follow the value from where it is wrong back to where it is still right (`navigate-codebase`).
- Read the commit behind the lines: `git log -L <start>,<end>:<file>`, and the review of its pull
  request. Some odd-looking lines are there because a reviewer asked for them.
- Decide what is right from the spec and the RFC, not from what the code does.
- On a page, trace each click: which calls run, in which order, and what happens if one fails, is
  slow, or the button is pressed twice. Usual finds: a state change that a later one undoes, an
  answer that arrives after the page moved on, a handler nobody calls.

## 4. Fix it

- Change the cause. Do not widen a `catch`, add a fallback, or loosen a check to hide the symptom.
- **Look at the other paths**: the page and its route, the browser flow and the device flow, the
  first consent and the repeated one, the two admin routes. Fix it there if it is the same bug, and
  report it if it is another.
- A bug that wrote wrong data is not over when the code is fixed. Say which documents are affected
  and how to find them. A maintainer decides what to do with them.

## 5. Finish

`run-checks`, and the reproduction again. Correct `/docs` or the spec if it described the wrong
behaviour. If the bug is in `.agents/pesudev-skills/oauth2/docs/known-issues.md`, say in the PR that
its line can go. The commit is `fix: <what is now right>`, and its body gives the cause and who it
affected.
