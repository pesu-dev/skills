---
name: change-academy-client
description: Change how PESU OAuth2 talks to PESU Academy's mobile API - sign-in, session refresh, the dispatcher, profile mapping, error handling, timeouts - safely, although it is unofficial and changes without notice. Use when PESU Academy changes, when sign-in or renewal breaks, or when a profile value is mapped wrongly.
---

# Changing the PESU Academy client

`src/lib/academy/client.ts` is the only file that sends anything to PESU Academy. Read
`.agents/pesudev-skills/oauth2/docs/academy.md` first.

## 1. Is it them or us?

If it broke without a change here, look at what PESU Academy answers now before you touch the code:
the status, the top-level keys, `login`, the message. pesu-dev/auth uses the same API, so an open
issue there may already describe it.

## 2. Rules

- Send what the official app sends: the same headers, fields and `menuId`. An extra field that "does
  not hurt" can stop working for everybody at once.
- Pick the error by what the caller should do. `AcademySessionExpiredError` makes the server sign in
  again with the password, so use it only when that can help. If it is thrown for a call that always
  fails, every request costs a password login.
- **Do not retry in the client.** `withAcademySession` tries once more, and that is all.
- Never put a password, a token or the body of an answer in an error message. Messages of
  `AcademyAuthError` reach the student.
- Keep the check that only a student's account can sign in (`nameAsInSSLC`), and the failure when it
  cannot be made.
- Keep the timeout. A request here holds a request there.
- Do not add a dependency for a call: copy what is needed.

## 3. Mapping the profile

`mapProfile` turns the answers into the fields of `AcademyProfile`, and `PROGRAM_MAPPING` and
`BRANCH_MAPPING` spell out abbreviations. An unknown one is passed on as it is.

- A changed value changes a claim in every app. Adding a missing branch is a fix. Rewording one that
  exists breaks apps that compare it.
- The campus comes from the SRN: `PES1` is RR, `PES2` is EC.
- Sign-in finds an existing student by PRN **or** SRN. A mapping mistake there gives a student a new
  account, or somebody else's. Test both.

## 4. Prove it

- `tests/unit/lib/academy/client.test.ts` passes a fake axios instance to the constructor. Cover the
  new answer, the old one if both can occur, a refusal, an HTML page and a timeout. Use invented
  values.
- Assert the request too: its fields, headers and address.
- One real sign-in, if the human gave you a login: the last step, once, and you report only that it
  worked and which keys came back.
- Update the spec and, after the merge, `.agents/pesudev-skills/oauth2/docs/academy.md`
  (`update-agent-skills`).
