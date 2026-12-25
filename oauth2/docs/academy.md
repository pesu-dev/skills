# PESU Academy

Everything the server knows about a student comes from the API of PESU Academy's mobile app. PESU
does not publish or support it, and it changes without notice. The resource API's design
(`docs/superpowers/specs/2026-10-23-resource-api-and-scopes-design.md`) has the full table of calls
and what was seen in real answers.

## The three calls

| Call       | Code                     | Note                                                                                     |
| ---------- | ------------------------ | ---------------------------------------------------------------------------------------- |
| Sign in    | `AcademyClient.login`    | Password in, profile and session out. A second call fetches the profile details          |
| Renew      | `AcademyClient.refresh`  | Swaps the 30-day refresh token for a new access token. The old refresh token stays valid |
| Everything | `AcademyClient.dispatch` | One URL for all data. `action`, `mode` and `menuId` choose what comes back               |

- Access tokens live 30 minutes (`accessTokenExpiryMinutes`).
- `dispatch` sends the bearer token alone. Do not add a `userId`: the student is the one the token
  belongs to.
- `login` succeeds only for an account with a student record (`nameAsInSSLC`), so staff and library
  accounts are refused. If the dispatcher is down, sign-in fails. Both are on purpose.
- Every call has a 15 second timeout.

## Errors

| Error                        | Means                                                                               |
| ---------------------------- | ----------------------------------------------------------------------------------- |
| `AcademyAuthError`           | Sign-in failed: wrong password, not a student, or PESU Academy did not answer       |
| `AcademySessionExpiredError` | The session was refused. Signing in again may help                                  |
| `AcademyRequestError`        | PESU Academy answered, but could not serve the call. Signing in again does not help |

PESU Academy often reports a failure with status 200: an HTML page, a `mobileAppTokenError`, or a
JSON object with only a `message`. `dispatch` recognises all three. A call without the `menuId` it
needs answers `Menu ID is required`.

## Sessions

`getAcademySession` in `src/lib/academy/session.ts` opens the vault and returns a session, never the
password. It tries, in order: the stored session until a minute before it ends, the refresh token,
and a password login. `withAcademySession` runs a call with that session, and if PESU Academy still
refuses it, signs in with the password once and repeats the call.

## Mapping data

`RESOURCES` in `src/lib/academy/resources.ts` has one definition per resource: the call, how to find
the rows, and `fields`, the list of what may leave the server. `pickFields` copies only those,
taking the first key that has a value, and drops blanks.

- Keys differ per call: `subjectCode`, `SubjectCode` and `courseCode` all occur. Attendance really
  is spelled `AttendancePercenrage`.
- Dates are milliseconds at midnight in India (`istDate`). The calendar's end date is the day after
  the last one.
- Text can be HTML (`htmlToText`) or have HTML entities (`decodeEntities`).
- Rows can carry the name and login id of the student. They stay out of `fields`.
- Without `?semester=`, the newest semester is used, and for ESA results the newest one that has
  results.
- `assignments` and `seating` are `pending`: no account has shown real data for them, so they answer
  501 rather than guess. `ACADEMY_MENU_IDS` can turn one on or change a `menuId` without a release.

## Looking at a real answer

Only when a human gave you a login for this, and only as often as you need: a handful of calls,
never in a loop, never in a test that runs by default.

1. Pass the login through the environment of one command. Do not write it to a file, a script, a
   commit or a note.
1. Print keys and types, not values: the answers contain names, parents' phone numbers and
   addresses.
1. Write test data by hand in the same shape, with invented values.
1. Record in the spec when it was checked and what was seen, without saying whose account it was.
