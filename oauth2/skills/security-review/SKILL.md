---
name: security-review
description: Security and privacy review of a PESU OAuth2 change - who can call what, forged and replayed requests, credentials and tokens, student data in answers and logs, limits, how access ends, workflows and dependencies. Use for any change to a flow, a route, stored data, logging, configuration, workflows or dependencies.
---

# Security review

What is protected, and the rules: `.agents/pesudev-skills/oauth2/docs/security.md`.

## 1. Who is on the other side

Go through the change once as each of these:

| Attacker                     | Has                                             | Tries to                                                                          |
| ---------------------------- | ----------------------------------------------- | --------------------------------------------------------------------------------- |
| A stranger                   | The public routes                               | Sign in as somebody, guess codes, make the server do expensive work               |
| A signed-in student          | A session                                       | Reach another student's or developer's things, become an admin                    |
| The owner of a malicious app | A client, its secret, students' consent         | Get more than was allowed, keep it after it was revoked, use another app's tokens |
| A website the student visits | The student's browser                           | Make it send a request here, put our page in a frame, redirect with a code        |
| Somebody with an old secret  | A used code, a rotated token, a replaced secret | Use it again                                                                      |

## 2. Ask

| Question                                          | How to check                                                                                          |
| ------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Who is the caller, and what proves it?            | A verified cookie or token. Never a `sub`, `client_id` or header taken as given                       |
| Is the right to this thing checked, here?         | In the query, in the route. Not in the page, and not only in the proxy                                |
| Does every other path check the same?             | The list of gates in `.agents/pesudev-skills/oauth2/docs/architecture.md`                             |
| What if a value is an object, a list or huge?     | Send `{"$ne": null}` and `["a"]` where a string belongs                                               |
| What if it is sent twice, or two at once?         | `Promise.all` in an integration test                                                                  |
| Where can this redirect to?                       | Registered URIs only, or a checked path of this site. Try `//evil.example`, `/\evil.example`          |
| Can another website trigger it?                   | Changes under `/api/internal` with a POST or similar. Never a GET                                     |
| What leaves in the answer, the log and the error? | Read the answer itself, not the code. No hash, no password, no session, no exception text             |
| Is a secret compared in constant time?            | `crypto.timingSafeEqual` or `verifyClientSecret`                                                      |
| What does it cost, and who limits it?             | Argon2, a password login at PESU Academy, a mail. A limit, with a key the caller cannot choose freely |
| How does this access end?                         | Revoke, suspend, rotate, delete, expire. Each one tested                                              |
| What does the student believe is happening?       | The consent screen's words, against what is stored and released                                       |

```bash
git diff origin/main...HEAD | grep -nE "^\+.*(console\.|err\.message|String\(err)"
git diff origin/main...HEAD | grep -niE "^\+.*(password|secret|_hash|refresh_token|BEGIN [A-Z ]*PRIVATE)"
git diff origin/main...HEAD -- .github | grep -nE "^\+.*(secrets\.|permissions|pull_request_target|github\.event)"
```

Read every hit: most are harmless names.

## 3. Prove it

Write the attack as a test, or send it to a local server. A gate that you only read is a gate you
believe in. Never try anything against staging or production.

## 4. Dependencies and workflows

`pnpm audit --prod`, and what the change adds compared with `main`. For a new package: who maintains
it, its licence, and what it runs at install. For a workflow: which code runs, with which secrets,
before or after review.

## 5. Report

Severity (`critical|high|medium|low`), the attacker, the steps, what they gain, and the fix. A
problem that is already on `main` goes **only** to the human, with a pointer to
`.github/SECURITY.md`: never in a PR, an issue, a commit or a branch name.
