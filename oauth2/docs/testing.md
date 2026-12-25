# Testing

| Suite       | Where                 | Runs with               | MongoDB                               | PESU Academy |
| ----------- | --------------------- | ----------------------- | ------------------------------------- | ------------ |
| Unit        | `tests/unit/`         | `pnpm test:coverage`    | Mocked                                | Mocked       |
| Smoke       | `tests/smoke.test.ts` | With the unit tests     | Atlas, only if a certificate is found | Not used     |
| Integration | `tests/integration/`  | `pnpm test:integration` | A real `mongo:7` container per file   | Mocked       |

There is no browser suite, so a page is checked by hand (`test-in-browser`).

```bash
pnpm test:unit tests/unit/lib/oidc/scopes.test.ts          # one file
pnpm test:unit -t 'rejects a reused code'                  # tests whose name matches
pnpm test:integration tests/integration/device-flow.test.ts
pnpm test:coverage                                         # the run that counts
```

**Coverage** must stay at 95% of lines, statements, functions and branches of `src/`, over the whole
suite. That says every line ran, not that a test would notice it breaking: `write-tests` has the
check for that. Never lower the threshold or exclude a file.

**The smoke test connects to a real cluster** when `scratch/mongo-dev.pem` or `MONGO_X509_CERT_PATH`
exists. Keep `MONGODB_URI` set to the local URI from `.env.example`, which ignores the certificate.

## Which suite

| The change                                             | Test                                                   |
| ------------------------------------------------------ | ------------------------------------------------------ |
| A function, a route's checks, an error                 | Unit                                                   |
| A page or component                                    | Unit, with Testing Library                             |
| A transaction, an index, a race, one-time use, a TTL   | Integration. A mock of MongoDB cannot show any of them |
| A flow over several routes, or a gate on more than one | Integration, and unit for the details                  |
| Revoking, suspending or deleting something             | Integration: show that access really ends              |

## How unit tests work here

- They mirror `src/`: `src/lib/oidc/jwt.ts` is tested in `tests/unit/lib/oidc/jwt.test.ts`. OAuth
  and resource routes are in `tests/unit/app/routes/`, internal ones in `tests/unit/app/api/`, and
  the repository's scripts in `tests/unit/scripts/`.
- A route is called directly with a `NextRequest`. Its `params` are a promise:
  `{ params: Promise.resolve({ clientId: 'cli_123' }) }`.
- MongoDB is replaced per call:

```ts
vi.mock('@/lib/db/connection', () => ({
  connectToDatabase: vi.fn().mockResolvedValue(null),
}));

vi.spyOn(Client, 'findOneAndUpdate').mockResolvedValueOnce(null);
```

- Component tests start with `// @vitest-environment jsdom`. Find elements by role and text, as a
  person would.

## How integration tests work here

`setupIntegrationMongo`, `resetDatabase` and `teardownIntegrationMongo` in
`tests/integration/setup.ts` start the container, empty it before each test and stop it. The tests
call the route handlers with `NextRequest`, one after another, as an app would. Copy the shape of
`tests/integration/device-flow.test.ts`.

They do not go through `src/proxy.ts`. Rate limits, CSRF and the sign-in requirement are tested in
`tests/unit/proxy.test.ts`.

## Traps

- **A mock agrees with whatever you wrote.** Assert the filter and the update a query was given, not
  only the response, or test it against the real MongoDB.
- **State carries over inside a file**: the limiters (`reset()`), `pendingCredentialStore`
  (`reset()`), the signing key (`resetKeyHolder`), and any environment variable you set. Put back
  what you change.
- **`vi.clearAllMocks()` does not undo a `spyOn`.** Use `mockResolvedValueOnce`, or restore it.
- **Never put real data in a test.** Use `PES1UG20CS999`, `student@pes.edu` and invented names.
- **Parallel integration files each start a container.** If Docker is short of memory, run them in
  smaller groups rather than skipping some.
