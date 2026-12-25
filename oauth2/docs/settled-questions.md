# Settled questions

Decided in a spec or a review. Do not propose them again or build them as part of something else,
unless you bring what the last column asks for. The specs are in `docs/superpowers/specs/`, and the
first one is `2026-09-03-oidc-authorization-server-design.md`.

| Proposal                                                | Outcome                                                                                        | Where                             | What would reopen it                        |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | --------------------------------- | ------------------------------------------- |
| Admins approve which scopes an app may ask for          | Rejected: the student decides on the consent screen. Admins review production, and can suspend | pesu-dev/oauth2#10                | The maintainer                              |
| A separate service for the resource API                 | Rejected: it lives in this app, and one module opens the vault                                 | The resource API spec             | Load that one instance cannot carry         |
| Let other apps use token exchange                       | Rejected: first-party client only, and not in `/docs`                                          | The first spec                    | Nothing                                     |
| The password or implicit grant                          | Rejected: apps must never see the password                                                     | The first spec                    | Nothing                                     |
| PKCE only for public clients, or `plain`                | Rejected: `S256` for every client                                                              | The first spec                    | Nothing                                     |
| Reading PESU Academy's website instead of the app's API | Rejected                                                                                       | The first spec                    | The API disappearing                        |
| Let a sign-in pass when the dispatcher is down          | Rejected: without the profile, the claims are wrong and staff accounts get in                  | The first spec, pesu-dev/oauth2#4 | Another way to tell                         |
| Add pesu-api as a dependency                            | Rejected: the few calls needed are written here                                                | Both early specs                  | Nothing                                     |
| Change pesu-auth to suit this project                   | Rejected: it is a separate public service                                                      | The first spec                    | An issue in pesu-dev/auth                   |
| A PRN, SRN or UUID as `sub`                             | Rejected: `usr_` and random characters, never reused                                           | The first spec                    | Nothing                                     |
| Extend a refresh token's life when it is used           | Rejected: 14 days from the sign-in                                                             | The first spec                    | The maintainer                              |
| A list of revoked access tokens                         | Deferred: they last an hour, and the resource API checks consent on every call                 | The first spec                    | A need to cut off `/api/v1/userinfo` sooner |
| Argon2 for codes and tokens                             | Rejected: they are long and random, and the hash is how they are found, so SHA-256             | pesu-dev/oauth2#11                | Nothing                                     |
| Device codes that live longer than 10 minutes           | Rejected                                                                                       | pesu-dev/oauth2#11                | The maintainer                              |
| Return data for `assignments` and `seating` by guessing | Rejected: 501 until a real answer has been seen                                                | The resource API spec             | A real answer with data                     |
| Pass on every field PESU Academy sends                  | Rejected: listed fields only                                                                   | The resource API spec             | Nothing                                     |
| Writing to PESU Academy, or changing a password there   | Not in this version                                                                            | The resource API spec             | A spec of its own                           |
| The app and its tools in `docker-compose.yml`           | Rejected: MongoDB only, on `127.0.0.1`                                                         | pesu-dev/oauth2#8                 | The maintainer                              |
| An animation library, gradients or glass effects        | Removed in the redesign, to match pesu-auth                                                    | pesu-dev/oauth2#9                 | A new design for both sites                 |
| Several instances behind a load balancer                | Not supported: limits and waiting credentials are in memory                                    | The first spec, and the code      | Moving both to a shared store               |

Ideas for later, which need a spec first: keeping PESU Academy's 30-day refresh token instead of the
password, two-factor sign-in here, and error tracking or analytics.
