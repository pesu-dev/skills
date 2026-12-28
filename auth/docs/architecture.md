# Architecture

The design decisions in pesu-auth that a change must not undo, and the facts about its frameworks
that the code relies on. What the service is, its layout, how a request is handled and the table of
errors are in the repository's own `docs/architecture.md`, which `tests/unit/test_docs.py` keeps in
step with the code: read that first, then the section here for the code you are about to touch.

## What the service is

A stateless FastAPI service that checks PESU credentials by signing in to PESU Academy, through the
API its mobile app uses, on the caller's behalf, and optionally returns the student's profile. It
stores nothing. PESU Academy is its **only** dependency: no database, cache server or queue. Every
counter, the rate limits' counts and the circuit breakers' states live in process memory, and
a restart loses them.

Deployed on Render (free tier, Singapore) as a single uvicorn worker: production at
`https://pesuauth.onrender.com`, staging at `https://pesuauth-dev.onrender.com`.

## Where things are

| Path                                        | Responsibility                                                                                                        |
| ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `app/app.py`                                | The FastAPI app: lifespan, middleware, exception handlers, all routes                                                 |
| `app/openapi.py`                            | `install_openapi`, which installs the OpenAPI override (below)                                                        |
| `app/cli.py`                                | `build_arg_parser()` and `main()`: the command line, the logging setup and uvicorn                                    |
| `app/pesu.py`                               | `PESUAcademy`: the login and profile calls, building the profile, the client lifecycle, `_upstream_call`              |
| `app/resilience.py`                         | `CircuitBreaker` and `Bulkhead` between the logins and PESU Academy, and their constants                              |
| `app/ratelimit.py`                          | The `/authenticate` rate limits, `client_ip`, `require_trusted_proxies` and the five rate-limit settings              |
| `app/models/request.py`                     | `RequestModel`, the `/authenticate` body                                                                              |
| `app/models/response.py`                    | `ResponseModel`, the body of a successful `/authenticate`                                                             |
| `app/models/error.py`                       | `ErrorResponseModel`, the body of every error, on every route                                                         |
| `app/models/profile.py`                     | `ProfileField` (the field names a caller can request) and `ProfileModel`                                              |
| `app/models/upstream.py`                    | The shapes read from PESU Academy: `LoginResponse`, `ProfileResponse`, `StudentInfo`, `StudentPhoto`, `ErrorEnvelope` |
| `app/models/metrics.py`                     | `MetricsModel` and friends: the `/metrics?fmt=json` view, built from a snapshot                                       |
| `app/models/health.py`                      | `HealthModel`, the `/health` body, and `Environment`, the values `PESU_AUTH_ENVIRONMENT` may take                     |
| `app/exceptions/base.py`                    | `PESUAcademyError(message, status_code, headers, detail, code)`, the base of every handled error, and `ErrorCode`     |
| `app/exceptions/authentication.py`          | `AuthenticationError` 401, `UpstreamError` 502, `ProfileFetchError` 502, `ProfileParseError` 422                      |
| `app/exceptions/request.py`                 | `RequestBodyParseError` 400, `RouteNotFoundError` 404, `MethodNotAllowedError` 405                                    |
| `app/exceptions/metrics.py`                 | `MetricsAuthorizationError` 401 with `WWW-Authenticate: Bearer`                                                       |
| `app/exceptions/limits.py`                  | `RateLimitError` 429; `UpstreamUnavailableError`, `ProfileUnavailableError`, `ServerBusyError` 503; all `Retry-After` |
| `app/metrics/`                              | `collector.py` (`MetricFamily`, `FAMILIES`, `MetricsCollector`), `middleware.py`, `prometheus.py`, `auth.py`          |
| `app/docs/*.py`                             | `ApiDocs` request and response examples per route, fed to the route decorators                                        |
| `app/templates/playground.html`             | The API Explorer at `/`: one self-contained file, no build step                                                       |
| `docs/`                                     | The repository's human documentation: architecture, development, testing, metrics, deployment                         |
| `openapi.json`                              | A generated copy of the schema, so that a PR's diff shows an API change; never edited by hand                         |
| `scripts/run_tests.py`                      | The canonical test runner (coverage, live-test fallback)                                                              |
| `scripts/benchmark/`                        | Load benchmarks against a running instance, and their analysis                                                        |
| `scripts/sync_agents.py`                    | Generates `.github/agents/` from the roles in the submodule; `--check` is the `sync-agents` hook                      |
| `scripts/export_openapi.py`                 | Writes the schema to `openapi.json`; `--check` is the `export-openapi` hook                                           |
| `.github/agents/*.agent.md`                 | GitHub Copilot custom agents, one generated wrapper per role; never edited by hand                                    |
| `.github/scripts/check_version_bump.py`     | Used by the *Version check* job                                                                                       |
| `.github/scripts/plan_version_update.py`    | Decides whether CI raises a pull request's version, for the *Generate files* job                                      |
| `.github/scripts/check_issue_assignment.py` | Used by the *Assigned to issue* check                                                                                 |
| `.github/scripts/check_skills_merge.py`     | Decides whether the Update agent skills workflow may merge its own pull request                                       |

## Module singletons and patch points

`app/app.py` creates `metrics = MetricsCollector()`, `pesu_academy = PESUAcademy(metrics)` (which
holds a circuit breaker for each call, `_login_breaker` and `_profile_breaker`, and the bulkhead,
`_bulkhead`), and the two rate limiters, `ip_rate_limiter` and `username_failure_limiter`. Nothing
else creates them; importing `app.metrics` has no side effects. Tests swap them with
`monkeypatch.setattr("app.app.metrics", ...)` and `patch("app.app.pesu_academy....")`, which works
because the middleware, handlers and routes look them up on the module at call time. Keep it that
way: never capture the singletons in a closure or default argument. The same goes for
`app.metrics.auth.METRICS_TOKEN`, which `require_metrics_token` reads at call time, for
`app.ratelimit.TRUSTED_PROXIES`, which `client_ip` reads at call time, and for
`app.pesu.httpx2.AsyncClient`, which the `wire` and `upstream` test fixtures replace. The autouse
`_fresh_limits` fixture (`tests/conftest.py`) gives every test limiters that are turned off, new
breakers and a new bulkhead, since all five would otherwise carry state from one test to the next.

## The upstream client

How the calls go and how the profile is read: `.agents/pesudev-skills/auth/docs/upstream.md`. What
must stay true of the code (the `change-upstream-client` skill has the full list):

- **One client per login.** `PESUAcademy.authenticate` creates an `httpx2.AsyncClient`, uses it for
  that login's calls only, and closes it in a `finally` with `_close_client_quietly`. No session
  state can pass between users, and nothing is cached between logins.
- **Closed exactly once on every path**, cancellation included. `_close_client_quietly` runs the
  close as a shielded task held in `_CLOSE_TASKS`, so a second cancellation during cleanup cannot
  abandon it, and `_aclose_client` logs and counts a failing close
  (`http_clients_total{event="close_failed"}`) instead of letting it replace the original error.
  `created - closed` in `http_clients_total` is **0** at rest.
- **Nothing reaches PESU Academy without passing the limits, the breakers and a slot.** The route
  checks the [rate limits](#rate-limits-the-circuit-breakers-and-the-bulkhead) first. Each call to
  PESU has its own circuit breaker. `PESUAcademy.authenticate` enters
  `self._login_breaker.admit(username)` and, only for a login with the profile,
  `self._profile_breaker.admit(username)`. An open circuit answers a 503 at once:
  `UpstreamUnavailableError` for the login's, `ProfileUnavailableError` for the profile's, so a
  login whose profile would be refused is turned away before its login is sent. `authenticate`
  then takes a slot with `self._bulkhead.permit(username)` (a 503 if none frees up within 5
  seconds), and calls the checks `admit` yielded once more, because a circuit can open while a
  login waits for its slot. With both circuits open, the login's 503 is the answer. A login
  without the profile never asks the profile's breaker, so it is neither turned away by it nor
  taken as its trial. The slot is held until the client is closed, so it caps open connections,
  not just logins.
- **Every call is measured, and reported to its breaker.** Each request to PESU Academy runs inside
  `_upstream_call(self._metrics, "<operation>", <breaker>)`, with that call's breaker
  (`self._login_breaker` or `self._profile_breaker`) and the response appended to the yielded sink.
  It is the only place that tells a breaker how its call went: no response (`httpx2.HTTPError`) or a
  `5xx` is a failure; any other response, a `401` and PESU's error envelope in an HTTP 200 included,
  is a success; cancellation and our own exceptions record nothing. It records
  `upstream_requests_total{operation,outcome}` (`success`, `error`, `cancelled`), for an `error`
  `upstream_errors_total{operation,reason}`, `upstream_latency_seconds{operation}` and, when a
  response exists, `upstream_responses_total{operation,status}`. The operations are `login` and
  `profile_fetch`, the members of `UpstreamOperation` (`app/metrics/collector.py`). A new one is
  added there, which also seeds its `upstream_circuit_state` and `upstream_circuit_opened_total`
  series. It gets its own breaker: made by `PESUAcademy._new_breaker`, with an entry in
  `_UNAVAILABLE_ERRORS`, and replaced for every test by `_fresh_limits` (`tests/conftest.py`). The
  metrics examples in `app/docs/metrics.py` and the repository's `docs/metrics.md` gain it too.
- **Responses are parsed into declared fields only.** `app/models/upstream.py` declares just what
  the service returns, so the rest of PESU's response (photos, addresses, parents' details, marks)
  never reaches a log, an exception or a repr. `LoginResponse.access_token` has `repr=False`.
- **No upstream call outside a request.** The lifespan only counts startup and shutdown, reads
  `PESU_AUTH_ENVIRONMENT` and sets `build_info`, so the app starts without reaching PESU Academy,
  and so does `TestClient(app)`.

## Error handling

- Raise a `PESUAcademyError` subclass for every expected failure; never return error dicts or build
  error `JSONResponse`s in routes.
- `code` is what callers branch on: a class attribute, one per class, never renamed or reused
  (`.agents/pesudev-skills/auth/docs/api-contract.md`). The base class's is `INTERNAL_ERROR`, and
  its `code=` argument overrides it for one instance.
- `message` is what a person reads: the exception's fixed default. `detail` is for the log: the
  username, what PESU answered. `pesu_exception_handler` logs `detail or message` and returns `code`
  and `message`.
- The three handlers that render an error build its body with `_error_response` in `app/app.py`, so
  its shape is defined in one place.
- Severity follows the status: 4xx is the caller's problem (logged at WARNING, no traceback); 5xx is
  ours or upstream's (`logging.exception`).
- 502 means PESU Academy did not answer with what we expected; 422 is reserved for a profile response
  we could not parse (their API changed); 500 is a bug.
- `http_error_handler` turns the framework's own `HTTPException`s into ours: 404
  `RouteNotFoundError`, 405 `MethodNotAllowedError` (with an `Allow` header built from every route
  matching the path), 400 `RequestBodyParseError` (a body FastAPI cannot read at all). Any other
  status, which nothing raises today, becomes a plain `PESUAcademyError` with the code `HTTP_ERROR`,
  so that a 4xx is never labelled `INTERNAL_ERROR`. So every error has the standard body and is
  counted under its class.
- `headers` on the exception go straight to the response (the metrics 401, the 405, and the
  `Retry-After` of the 429 and the 503s use it).
- Each handler increments `errors_total{type=<exception class>}` exactly once. The middleware counts
  the status separately, so one failed request produces one error sample and one status sample.

## Middleware ordering facts

Starlette installs `ExceptionMiddleware` **below** user middleware and `ServerErrorMiddleware`
**above** it. So a handled error reaches `record_request_metrics` as an ordinary 4xx/5xx response,
while an unhandled exception arrives as an exception: the middleware records a 500 itself before
re-raising, and `unhandled_exception_handler` adds the security headers to its own response because
`security_headers_middleware` never sees it. `scope["route"]` is only populated after `call_next`,
so route labels are read afterwards.

## OpenAPI override

`install_openapi(app)` in `app/openapi.py`, called in `app/app.py` before the routes are added,
replaces `app.openapi` with `_openapi_without_phantom_validation_errors`, which:

- deletes the auto-generated 422 `HTTPValidationError` responses (this API returns 400 instead) but
  keeps the real `/authenticate` 422, documented with `ErrorResponseModel`;
- puts each route's documented examples back as written (`_restore_documented_examples`), because
  FastAPI drops every null from the schema, which would show a field with no value as absent.

The schema is built on the first call, so it includes the routes added after the install, and is
cached on `app.openapi_schema`. Tests reset it with `app.openapi_schema = None`. Both helpers take
the app as an argument: `app/openapi.py` cannot import `app.app`, which imports it.

`scripts/export_openapi.py` writes the same schema to `openapi.json`, with sorted keys and `0.0.0`
wherever the version was: in `info.version` and in the `/health` examples. Every PR raises the
version, so the real one would change the file in every PR and make open PRs conflict. The schema
the app serves keeps the real version.

## Configuration

- CLI flags, from `build_arg_parser()` in `app/cli.py`: `--host` (default `0.0.0.0`), `--port`
  (default from `PORT`, else 5000), `--debug` (DEBUG logging and uvicorn reload). `main()` sets up
  logging and hands uvicorn the app by import string: `--debug`'s reload needs one, and `app/cli.py`
  must not import `app.app`, which imports it to run `main()` under `python -m app.app`.

- The app reads eight environment variables:

  - `PORT`, through the `--port` default.
  - `METRICS_TOKEN`, **once at import** (`app/metrics/auth.py`), where unset or blank means
    `/metrics` is open.
  - `PESU_AUTH_ENVIRONMENT`, **once in the lifespan**, stored on `app.state.environment` and reported
    by `/health`. It must be `development` (the default when unset), `staging` or `production`; any
    other value raises `ValueError`, so uvicorn exits with code 3. Render sets `staging` on
    pesuauth-dev and `production` on pesuauth.
  - The rate-limit settings, **once at import** (`app/ratelimit.py`), because the limiters in
    `app/app.py` are built from them: `PESU_AUTH_IP_RATE_LIMIT` (default 20),
    `PESU_AUTH_IP_RATE_WINDOW_SECONDS` (60), `PESU_AUTH_USERNAME_FAILURE_LIMIT` (5),
    `PESU_AUTH_USERNAME_FAILURE_WINDOW_SECONDS` (900) and `PESU_AUTH_TRUSTED_PROXIES` (unset). Each
    must be a whole number, a window at least 1 and the rest at least 0 (a limit of `0` turns it off).
    Anything else, blank included, raises `ValueError` at import: the app exits with code 1, and every
    test errors at collection. `PESU_AUTH_TRUSTED_PROXIES` unset is refused in `staging` and
    `production` by `require_trusted_proxies` in the lifespan (exit code 3), so both Render services
    need it: `3` for Render's proxy chain (the `change-rate-limits` skill has the evidence).

  `tests/unit/test_docs.py` fails if `docs/development.md` misses one.

- `.env` is read by the test suite and the benchmark scripts only, never by the app.

- The Docker image (`Dockerfile`) is `python:3.14-slim-trixie`, installs from the lock with
  `uv sync --locked --no-dev`, copies only the virtualenv and `app/` into the runtime stage, runs as
  UID 10001, and starts `python -m app.app`.

## Scaling limits to keep in mind

`MetricsCollector`, the rate limiters, the circuit breakers and the bulkhead are deliberately
unsynchronised: correct on one event loop, because none of them awaits between reading and writing
its state, and wrong on a free-threaded build. Under `uvicorn --workers > 1` each process would keep
its own counters, its own breakers and its own limits, so every limit would be as many times
looser as there are workers. Anything that introduces multiple workers or threads must revisit
all of them.

## Rate limits, the circuit breakers and the bulkhead

What they do, their defaults and how the client's address is found are in the repository's
`docs/architecture.md` ("How a request is handled", "Calls to PESU Academy", "Rate limits",
"Finding the client's address"); the README's "Rate limits" section is what callers are told. The
order of checks for a `/authenticate` request is: validation (400), the client's limit, the
username's failed logins (both 429), the login's circuit breaker and, for a login with the profile,
the profile's (503), a bulkhead slot (503), those breakers again, then PESU Academy. None of them
calls PESU, and none of them holds any user data except the limiters' keys (client addresses and
casefolded usernames). Change the limits with the `change-rate-limits` skill and the breakers or
the bulkhead with `change-upstream-client`.
