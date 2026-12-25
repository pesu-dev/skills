---
name: review-change
description: Review a PESU OAuth2 diff, your own before a PR or someone else's, against a checklist built from this repository's real mistakes - a gate missing on one path, races, transactions, answers that say too much, broken apps, tests that prove nothing, size - and verify suspicions by running code. Use before opening any PR and when asked for a review.
---

# Reviewing a change

```bash
git fetch origin
git diff origin/main...HEAD --stat && git diff origin/main...HEAD
git status --short
gh pr diff <n> --repo pesu-dev/oauth2                 # somebody else's
```

Read each changed file in full, and the issue and spec.

## Checklist

**Scope**

- Does it do what was asked, and only that? Is it one piece of functionality?
- Does it contradict a spec, or repeat a row of
  `.agents/pesudev-skills/oauth2/docs/settled-questions.md`?
- Could it be smaller? A layer, option or helper with one use, a wrapper around one call, and
  handling for a case that cannot occur should go.

**Gates** (`.agents/pesudev-skills/oauth2/docs/architecture.md`)

- Name every path to the changed behaviour: page and route, browser and device flow, first and
  repeated consent, each grant. Find the line that checks each gate on each path.
- Is ownership part of the query? Are users filtered by `deleted_at: null`?
- Does the page rely on something that only the page checks?

**State** (`change-data-model`)

- Two requests at once: can both pass the check? One-time things are claimed in one step.
- A failure in the middle: what is left behind? Every call in a transaction has the session.
- A retry of the transaction: is a mail or a call to PESU Academy sent twice?
- Documents written before this change: do they still work, `.lean()` included?
- Is there now a new way to get access without a way to end it?

**The contract** (`.agents/pesudev-skills/oauth2/docs/api-contract.md`)

- Would an app that works today notice? Statuses, codes, fields, claims, lifetimes, limits.
- Do the code, `/docs`, discovery and the spec say the same?

**Answers and errors** (`security-review`)

- Is every returned field needed, and named? Does an error say too much, or put an exception's text
  in an answer?

**Next.js and React**

- Nothing reads the configuration at module level. `connectToDatabase()` comes before each query.
- Effects clean up, and an old answer cannot overwrite a newer one. Buttons are off while a request
  runs.
- Props of client components contain only what the browser may see.

**Tests** (`write-tests`)

- Would each new test fail without the change? Try the ones you doubt.
- Are the refusals tested? Is a race or a transaction tested against the real MongoDB?
- Was a test loosened, skipped or deleted?

**Words**

- Student-facing text is true, and says what is shared and stored.
- Comments say why. No banners, numbered steps or filler.

**The rest**

- The version is above the one on `main`. No unexplained dependency, no change in `pnpm-lock.yaml`
  without one in `package.json`, no reformatting.

## Verify

For each suspicion, run something: a test you write for it, a request to a local server, the change
undone. A blocking finding needs a failure scenario. Then `run-checks`.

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
