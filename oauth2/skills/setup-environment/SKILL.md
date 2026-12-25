---
name: setup-environment
description: Get a working PESU OAuth2 checkout - clone with the skills submodule, Node and pnpm or Docker only, .env with local secrets, the local MongoDB, hooks and remotes - and repair a broken one. Use the first time in a clone, when the machine has no Node, or when a command fails for reasons unrelated to your change.
---

# Setting up PESU OAuth2

## 1. Clone

```bash
git clone --recurse-submodules https://github.com/pesu-dev/oauth2.git && cd oauth2
# already cloned: git submodule update --init
```

## 2. Install

You need Node (24 in CI, 22 also works), [pnpm](https://pnpm.io/) and Docker. Docker runs the local
MongoDB and the integration tests.

```bash
pnpm install
.githooks/install.sh
```

**No Node on the machine?** Section 5 runs everything in a container.

## 3. Configure

```bash
cp .env.example .env
for name in VAULT_MASTER_KEY TOKEN_EXCHANGE_SECRET SESSION_SECRET; do openssl rand -hex 32; done
```

Put one of the three values next to each name in `.env`. Keep the `MONGODB_URI` line. **Without it
the app connects to the staging cluster.** Leave the mail settings empty: mail is then printed to
the console.

Never print, commit or copy `.env`. To see which names are set:
`grep -oE '^[A-Z_]+=.' .env | cut -d= -f1`.

## 4. Check it works

```bash
docker compose up -d --wait
pnpm typecheck && pnpm lint && pnpm test:unit
pnpm dev                                      # in the background; http://localhost:3000/health
node --env-file=.env .agents/skills/run-locally/scripts/flow.mjs code
```

## 5. Without Node

```bash
docker build --target deps -t oauth2-tools .          # again whenever pnpm-lock.yaml changes
docker run --rm -it -p 127.0.0.1:3000:3000 \
  -v "$PWD":/app -v /app/node_modules -v /var/run/docker.sock:/var/run/docker.sock \
  -e TESTCONTAINERS_HOST_OVERRIDE=host.docker.internal \
  -e MONGODB_URI='mongodb://host.docker.internal:27017/oauth2?directConnection=true' \
  oauth2-tools sh
```

Every `pnpm` and `node` command of these skills works in that shell, and the server is reachable
from the browser of the machine. This is for Docker Desktop. On Linux, replace the `-p` option with
`--network host`, and both names `host.docker.internal` with `127.0.0.1`.

- Mounting the Docker socket gives the container control of Docker. Only the integration tests need
  it: leave it out when you run code you do not trust.
- The image has no git. Run git on the machine, and compare the version by eye (`bump-version`). The
  unit tests that need git are skipped.
- Do not install the hooks: they call `pnpm` on the machine. Run `pnpm typecheck` and `pnpm lint` in
  the container before each commit instead.

## Repairs

| Symptom                                                 | Fix                                                                                              |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `origin` is a fork                                      | `git remote set-url origin https://github.com/pesu-dev/oauth2.git && git fetch origin`           |
| `AGENTS.md` or `.agents/skills` is a broken link        | `git submodule update --init`                                                                    |
| A request hangs, then fails with a buffering timeout    | MongoDB is not running: `docker compose up -d --wait`                                            |
| `querySrv` errors, or a certificate is asked for        | `MONGODB_URI` is missing from `.env`                                                             |
| "Transaction numbers are only allowed on a replica set" | A MongoDB other than the one in `docker-compose.yml`                                             |
| Port 27017 or 3000 is in use                            | See what uses it: `lsof -nP -iTCP:3000 -sTCP:LISTEN`. Ask before stopping what you did not start |
| A field you added to a model is not saved               | Restart `pnpm dev`: models are kept across reloads                                               |
| Integration tests cannot find Docker                    | Start Docker. With Colima, `tests/integration/setup.ts` finds its socket                         |
| Tokens stop working when the server restarts            | Expected locally: without `TOKEN_SIGNING_KEY_PATH`, each start makes a new signing key           |
| `pnpm` changed `pnpm-lock.yaml` without being asked     | `pnpm install --frozen-lockfile`, and `git checkout -- pnpm-lock.yaml`                           |
