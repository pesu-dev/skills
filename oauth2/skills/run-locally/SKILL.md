---
name: run-locally
description: Run PESU OAuth2 on your machine with a local MongoDB and try whole flows against it - code with PKCE, refresh, revoke, device flow, portal, admin - without a PESU Academy login, or run the production image. Use to see a change work or to reproduce a report.
---

# Running PESU OAuth2 locally

```bash
docker compose up -d --wait
grep '^MONGODB_URI=' .env                    # must be the 127.0.0.1 one; without it, this is staging's data
pnpm dev                                     # in the background; note its process id
curl -s localhost:3000/health
```

## Without a PESU Academy login

`flow.mjs` next to this file writes an invented student and app to the local database, signs the
session cookie itself, and walks through a flow as an app would. It prints a line for each step, and
fails if one did not do what it should.

```bash
node --env-file=.env .agents/skills/run-locally/scripts/flow.mjs code      # consent, PKCE, refresh, revoke
node --env-file=.env .agents/skills/run-locally/scripts/flow.mjs device    # the device flow
node --env-file=.env .agents/skills/run-locally/scripts/flow.mjs session   # prints a cookie for the browser
```

The student is also an admin, so `session` opens the portal, settings and admin pages. Run `code`
and `device` before and after a change: an existing app does the same. For another case, copy the
file outside the repository and change it: a suspended client, another client's code, two requests
at once.

It does not cover the sign-in at PESU Academy, the vault, or data under `/api/v1`. The integration
tests do, with PESU Academy replaced.

## One request

```bash
curl -s localhost:3000/.well-known/openid-configuration
curl -si localhost:3000/oauth2/token -d grant_type=authorization_code -d client_id=cli_x
curl -si localhost:3000/api/internal/portal/clients -H "Cookie: <from session>"
```

Writing to `/api/internal` also needs `-H 'Origin: http://localhost:3000'`: the proxy refuses it
otherwise, which is worth trying too. Ten sign-ins or sixty token requests in a minute, and you get
a 429. Restarting the server clears that.

An app of your own: `node --env-file=.env scripts/seed_client.mjs --redirect-uri <uri>` prints a
client id and secret. It refuses a database that is not local. **`scripts/seed_admin.mjs` does not
refuse**: never run it without a local `MONGODB_URI`.

## With a PESU Academy login

Only when the human gave you one for this task, or signs in themselves in the browser. It is the
only way to see sign-in, a delegated consent and real data. Sign in once and reuse the session. What
comes back is a real person's data: look at it, do not save it, and use invented values in anything
you show.

## The production image

For dependency, `Dockerfile` or startup changes:

```bash
docker build -t pesu-oauth2 .
docker run --rm -p 127.0.0.1:8080:8080 --env-file .env \
  -e MONGODB_URI='mongodb://host.docker.internal:27017/oauth2?directConnection=true' \
  -e ISSUER_URL=http://localhost:8080 pesu-oauth2
curl -s localhost:8080/health && curl -s localhost:8080/.well-known/openid-configuration
```

On Linux, use `--network host` and `127.0.0.1` instead, as in `setup-environment`. With
`-e APP_ENV=staging` it demands every secret, as on Render: try it when you add one.

## Looking at the database

```bash
docker compose exec -T mongo mongosh --quiet oauth2 --eval 'db.consents.find().toArray()'
```

## Afterwards

Stop what you started, by its process id, and `docker compose down`. Add `-v` only to throw the
local data away. In the report, give the requests, what came back, and what you did not run.
