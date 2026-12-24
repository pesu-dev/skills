---
name: run-locally
description: Run pesu-auth locally from source or as the Docker image and smoke-test every endpoint (the API Explorer, Swagger, /health, /authenticate, /metrics with and without METRICS_TOKEN, /readme, unknown paths), reproducing what the CI container checks verify. Use to verify a change end to end, reproduce a bug, or check the image builds.
---

# Running pesu-auth locally

## From source

```bash
uv run python -m app.app --debug          # http://localhost:5000, DEBUG logs, auto-reload
uv run python -m app.app --port 5001      # another port (or PORT=5001)
METRICS_TOKEN=local-secret uv run python -m app.app   # with /metrics protected
```

Startup makes no call to PESU Academy, so the app starts offline; only `/authenticate` needs to
reach pesuacademy.com. Run the server in the background or a second shell, and stop it when you are
done.

The rate limits apply locally too: 20 `/authenticate` requests a minute from one address, and 5
failed logins per username in 15 minutes (the `INVALID_USER` request below counts as one). For
repeated runs, start the server with them off:
`PESU_AUTH_IP_RATE_LIMIT=0 PESU_AUTH_USERNAME_FAILURE_LIMIT=0 uv run python -m app.app`. Never send
the test account a wrong password.

## Smoke test

```bash
curl -s -o /dev/null -w "%{http_code}\n" localhost:5000/                  # 200 API Explorer
curl -s -o /dev/null -w "%{http_code}\n" localhost:5000/docs              # 200 Swagger UI
curl -s localhost:5000/health                                             # {"status":true,...,"environment":"development"}
curl -sI localhost:5000/health                                            # HEAD 200, with the security headers
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" localhost:5000/readme   # 308 https://github.com/pesu-dev/auth
curl -s localhost:5000/metrics | head -5                                  # Prometheus text
curl -s "localhost:5000/metrics?fmt=json" | python -m json.tool | grep -A2 upstreamCircuitState   # login and profile_fetch 0: closed
curl -s "localhost:5000/metrics?fmt=json" | python -m json.tool | head -20
curl -s "localhost:5000/metrics?fmt=xml"                                  # 400 VALIDATION_ERROR, standard error body
curl -s localhost:5000/nope                                               # 404 ROUTE_NOT_FOUND, standard error body
curl -s -X POST localhost:5000/authenticate -H 'Content-Type: application/json' \
  -d '{"username": "", "password": "x"}'                                  # 400 VALIDATION_ERROR
curl -s -X POST localhost:5000/authenticate -H 'Content-Type: application/json' \
  -d '{"username": "INVALID_USER", "password": "wrong"}'                  # 401 INVALID_CREDENTIALS (real PESU call)
```

A real login with the test account (do not print the response's profile values into logs or
reports):

```bash
set -a; . ./.env; set +a
curl -s -X POST localhost:5000/authenticate -H 'Content-Type: application/json' \
  -d "{\"username\": \"$TEST_PRN\", \"password\": \"$TEST_PASSWORD\", \"profile\": true}" \
  | python -c 'import json,sys; b=json.load(sys.stdin); p=b.get("profile", {}); print(b["status"], sorted(k for k, v in p.items() if v is None))'
```

That prints the status and which fields came back null, never the values.

With `METRICS_TOKEN` set: `/metrics` without a header is 401 `METRICS_TOKEN_INVALID` with
`WWW-Authenticate: Bearer` (`curl -si`), and `-H "Authorization: Bearer local-secret"` is 200.

## Docker (what the CI container checks verify)

```bash
docker build . --tag pesu-auth-test
docker run --rm pesu-auth-test id -u                                     # 10001
docker run --rm --name pesu-auth-smoke -d -p 127.0.0.1:5000:5000 pesu-auth-test
# Like CI: wait up to 60s for /health, then up to 60s for Docker's HEALTHCHECK to report healthy
for i in $(seq 60); do curl --fail --silent --max-time 1 http://127.0.0.1:5000/health && break; sleep 1; done
for i in $(seq 60); do [ "$(docker inspect --format '{{.State.Health.Status}}' pesu-auth-smoke)" = healthy ] && break; sleep 1; done
docker inspect --format '{{.State.Health.Status}}' pesu-auth-smoke      # healthy
docker logs pesu-auth-smoke | tail -20
docker stop pesu-auth-smoke
```

The image has a `HEALTHCHECK` that requests `/health` from inside the container: every second
while it starts (10 seconds), then every 30 seconds, when three failures in a row mark it unhealthy.
`docker ps` shows the status, and `docker inspect --format '{{json .State.Health}}' pesu-auth-smoke`
the probe's last results. The probe reads `PORT` (default 5000), as the app does, so a container
whose command passes `--port` without a matching `PORT` answers `/health` from outside but never
turns `healthy`. To check the port Render uses, run with `-e PORT=10000 -p 127.0.0.1:10000:10000`
and use port 10000. CI's *Container security & smoke test* waits for `healthy` too, and prints the
container logs when it fails.

The image starts as `development` with nothing set. To start it as `staging` or `production`, pass
`-e PESU_AUTH_TRUSTED_PROXIES=<n>` too (`1` behind one reverse proxy that appends to
`X-Forwarded-For`): without it the app refuses to start and the container exits with code 3.

Run it whenever the change touches runtime code paths used at startup, dependencies, `uv.lock` or
the `Dockerfile`. The image copies only `pyproject.toml`, `uv.lock`, `README.md` and `app/` into the
build, and only the virtualenv and `app/` into the runtime image; a new runtime file outside `app/`
must be added to the `Dockerfile`.

## Report

List each request with its status and the relevant part of the body (never credentials or personal
data), and whether Docker was built, ran as UID 10001, answered `/health` and turned `healthy`.
