---
name: write-tests
description: Write PESU OAuth2 tests that prove behaviour - choosing unit or integration, mocking MongoDB and PESU Academy, refusals, races, one-time use, access ending, components - and check with deliberate mistakes that they would notice a regression. Use whenever adding or changing tests.
---

# Writing tests

Background, recipes and traps: `.agents/pesudev-skills/oauth2/docs/testing.md`.

## 1. First, and red

Write the test before the code, and run it. It must fail because the behaviour is missing: a failed
assertion with the wrong value, not an import error. For a bug, it reproduces the report.

## 2. Pick the suite

Unit by default. Integration when the answer depends on MongoDB: a transaction, an index, two
requests at once, one-time use, expiry, or access that must end. Put it in the file that covers the
behaviour already. Make a new file only for something new.

## 3. What to cover

For a route or a flow, one test for each line that applies:

- it works, and **what was written** is right, not only what was answered;
- not signed in, an expired or forged session;
- signed in, but not the owner, not a tester, not an admin;
- a suspended client, a client in testing, a deleted student;
- each parameter missing, malformed, or of the wrong type (an object where a string belongs);
- a wrong secret, another client's code or token, a used one, an expired one;
- twice at once;
- PESU Academy or the mail server failing in the middle;
- what must **not** be in the answer or the log.

## 4. Style

- The name says the behaviour: `refuses a code that belongs to another client`, not `test 3`.
- One behaviour per test. Prepare, act, assert.
- Assert the exact status and the exact `error`. `toBeTruthy()` on an answer proves little.
- Invented data only: `PES1UG20CS999`, `student@pes.edu`, `usr_student`.
- Time: `vi.useFakeTimers()`, or a stored date in the past. Never wait.
- Mock what is outside: the connection, PESU Academy, mail. Do not mock the function under test, or
  the one whose agreement with it you are testing.
- Copy a neighbour: `tests/unit/app/api/portal/secret.test.ts` for an internal route,
  `tests/unit/app/routes/token.test.ts` for a public one,
  `tests/integration/device-flow.test.ts` for a flow, `tests/unit/app/settings-page.test.tsx` for a
  page.

Two requests at once:

```ts
const results = await Promise.all([redeem(code), redeem(code)]);
expect(results.map((r) => r.status).sort()).toEqual([200, 400]);
```

## 5. Break it on purpose

Coverage shows that a line ran, not that a test would notice it change. For each behaviour the
change adds or fixes, break it in the smallest way a caller would notice, and see a test fail:

| The change adds                 | Break it by                                          |
| ------------------------------- | ---------------------------------------------------- |
| A gate or a check               | Deleting it, or inverting its condition              |
| A fix                           | Putting the old line back                            |
| A condition in a filter         | Removing it: `owner_sub`, `deleted_at`, `revoked_at` |
| A limit or a lifetime           | Moving it by one                                     |
| A status or an error code       | Returning another                                    |
| A step in a transaction         | Dropping its `{ session }`, or the step              |
| Something left out of an answer | Putting it in                                        |

1. Commit or stage the real change, so that `git checkout -- <file>` undoes only the mistake.
1. Make one mistake, and run the tests that should catch it.
1. Undo it. `git diff` must be empty before the next one. Never commit a mistake.
1. If every test still passes, a test is missing. Write it, see it catch the mistake, then undo.

List the mistakes and the tests that caught them in the PR.

## Do not

Skip or loosen a failing test, exclude a file from coverage, assert on a mock you just told what to
return, share state between tests, connect to Atlas, or call PESU Academy.
