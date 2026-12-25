# Data model

Ten MongoDB collections, one file each in `src/lib/db/models/`, through Mongoose. Field names in the
database are `snake_case`. `change-data-model` is the skill for changing any of this.

| Collection            | Model               | Holds                                                     | Ends when                                                                 |
| --------------------- | ------------------- | --------------------------------------------------------- | ------------------------------------------------------------------------- |
| `users`               | `User`              | One student: `sub`, names, PRN, SRN, class, email, phone  | Never. Deleting an account sets `deleted_at`, and the `sub` is not reused |
| `clients`             | `Client`            | One app: owner, redirect URIs, status, hash of its secret | Never                                                                     |
| `client_testers`      | `ClientTester`      | Who may use a testing app besides its owner               | The owner removes the tester                                              |
| `production_requests` | `ProductionRequest` | Requests to go to production, and who decided             | Never                                                                     |
| `admins`              | `Admin`             | The `sub` of each admin                                   | By hand. Only `scripts/seed_admin.mjs` adds one                           |
| `consents`            | `Consent`           | What a student allowed an app: scopes and mode            | The student revokes it or deletes the account                             |
| `vault`               | `Vault`             | A student's sealed PESU Academy credentials and session   | Deleted in settings, with the last delegated consent, or the account      |
| `authorization_codes` | `AuthCode`          | Hash of a code, and what it grants                        | Used once, or after 10 minutes (TTL index)                                |
| `device_codes`        | `DeviceCode`        | Hashes of a device's two codes, and the decision          | Used once, or after 10 minutes (TTL index)                                |
| `refresh_tokens`      | `RefreshToken`      | Hash of a refresh token, its family and its successor     | Marked with `revoked_at`; old documents stay                              |

## Uniqueness the code relies on

- `users.sub`, `clients.client_id`, `admins.sub` and `vault.sub`.
- One consent per student and app (`sub` + `client_id`), and one tester entry per app and student.
- `code_hash`, `token_hash`, `device_code_hash` and `user_code_hash`.

Nothing makes a PRN or an SRN unique in the database. Sign-in finds the student by either, among
users that are not deleted, so a deleted student who comes back gets a new `sub`.

## Rules

- **Filter users by `deleted_at: null`** in every lookup that signs in, authorizes or releases data.
- **Store a hash of anything that works as a key**: SHA-256 for codes and tokens, because the hash
  is how they are found, and Argon2id for client secrets.
- **Claim a one-time thing in one step**: `findOneAndDelete`, or `findOneAndUpdate` with the state
  you expect in the filter. Reading first and writing after lets two requests both win.
- **What belongs together goes in one `withTransaction`**: consent, vault and code; both sides of a
  refresh; everything an account deletion touches. Pass `{ session }` to **every** call in it, and
  create with the array form: `Model.create([doc], { session })`. A call without the session runs
  outside the transaction and stays when it is rolled back.
- **`withTransaction` can run its function more than once.** Keep mail, calls to PESU Academy and
  anything else that cannot be repeated outside it.
- MongoDB has to be a replica set for transactions. The one in `docker-compose.yml` is.

## Changing the shape

There is no migration tool. Both clusters hold documents written by every earlier version, so new
code has to read old documents.

- A new field is optional or has a default, and the code copes when it is missing. **A schema
  default is not applied by `.lean()`**: an old document read that way has `undefined`.
- Mongoose creates a missing index when the app connects. It does not change or drop an existing
  one: that is done by hand on staging and production, by a maintainer.
- A new unique index fails to build if the data already breaks it, and the app starts anyway. Say in
  the PR how to check the data first.
- Renaming or removing a field, or changing what a value means, takes two releases: write both and
  read either, then clean up. Ask first.
