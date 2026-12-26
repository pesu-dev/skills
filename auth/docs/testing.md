# Testing

How to run the pesu-auth test suite, what to watch out for, and the recipes for tests that fit. The
layout, the coverage rules, the live tests and the benchmarks are described in the repository's own
`docs/testing.md`; this file adds what an agent needs on top.

## Layout

| Path                                                 | What lives there                                                                                                                                                                                                                                                                                                                                  | Network                      |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| `tests/unit/`                                        | One file per concern: `test_pesu.py` (the calls to PESU), `test_pesu_profile.py`, `test_pesu_resilience.py`, `test_authenticate_flow.py` (the whole app with PESU mocked on the wire), `test_app_unit.py`, `test_cli.py`, `test_metrics_*.py`, `test_openapi_docs.py`, `test_openapi_contract.py`, `test_docs.py`, ...                            | None: PESU Academy is mocked |
| `tests/unit/conftest.py`                             | The upstream fixtures (`upstream`, `wire`, `make_response`, `multipart_fields`), `collector`, `pesu`, `login_ok` and `clients` for tests of `PESUAcademy`, and every other constant the unit tests use                                                                                                                                            |                              |
| `tests/functional/test_authenticate_functional.py`   | `PESUAcademy` against the real PESU Academy; the tests with credentials log in through `live_authenticate`                                                                                                                                                                                                                                        | **Live**                     |
| `tests/functional/test_upstream_shape_functional.py` | The shape test: one login with a profile, comparing the shape of PESU's responses with the fixture payloads' (`check_upstream_shape`)                                                                                                                                                                                                             | **Live**                     |
| `tests/integration/test_app_integration.py`          | The full app through `TestClient`, with its real lifespan                                                                                                                                                                                                                                                                                         | **Live**                     |
| `tests/conftest.py`                                  | `load_dotenv()`, `PROFILE_VARIABLES` (one `TEST_*` variable per profile field), the live-profile checks, `live_authenticate`, the fixture payloads (`login_payload`, `profile_payload`, `full_profile`, `secrets`), the shape check, the autouse `_metrics_token_unset` and `_fresh_limits`, and the forced order unit → functional → integration |                              |

The tests marked `@pytest.mark.secret_required` log in with the `TEST_*` account from `.env`, and
the ones that fetch a profile compare every field with its variable. The other functional and
integration tests still call pesuacademy.com (with invalid credentials), so only `tests/unit/` runs
offline.

## Running

```bash
uv run python scripts/run_tests.py                   # the canonical run: coverage gate, live-test fallback
uv run pytest tests/unit -q                          # offline, under a minute
uv run pytest tests/unit/test_pesu.py::test_name -v  # one test
uv run pytest -m "not secret_required"               # everything that needs no credentials (needs internet)
uv run pytest -m secret_required -v                  # the live tests only
uv run pre-commit run --all-files --hook-stage manual   # every hook, the tests included
```

`scripts/run_tests.py` runs `pytest --cov --cov-report=term-missing --disable-warnings -v -s`.
Coverage is configured once, in `[tool.coverage]` in `pyproject.toml`: it measures `app/`,
`scripts/` and `.github/scripts/`, counts branches, and fails under **100%**. If any of
`TEST_EMAIL`, `TEST_PRN`, `TEST_SRN`, `TEST_MOBILE` or `TEST_PASSWORD` is missing, the runner adds
`-m "not secret_required"` and warns **"Live PESU tests skipped"** (also as a GitHub Actions
annotation and in the step summary). A run with that warning is a **partial** run; report it as
such, never as a full pass.

## The live tests

- PESU Academy allows several sessions per account, so concurrent logins do not fail each other. The
  rules are about load and honest timings instead: run the live tests when a change needs them, once,
  never in a loop, never alongside another live run or a benchmark, and never with `-n`.
- Never print, log or paste the values of `TEST_*` variables. The live checks name mismatched fields,
  never their values; keep it that way.
- Pull requests come from branches of `pesu-dev/auth`, which get the `TEST_*` secrets, so CI runs
  the live tests on every PR (except Dependabot's, which get no secrets), in the merge queue and on
  pushes to `dev`. A local live run still catches a problem with a change to `app/pesu.py`,
  `app/models/upstream.py` or the `/authenticate` path before it is pushed. Do it when credentials
  are available.
- A live failure on a field comparison after a PESU app release usually means their API changed (see
  `.agents/pesudev-skills/auth/docs/upstream.md`), not that the code did.
- Every live test that calls `PESUAcademy` logs in through `live_authenticate`
  (`tests/conftest.py`): `await live_authenticate("TEST_EMAIL", profile=True)` logs in as
  `TEST_EMAIL` with `TEST_PASSWORD` and returns the service's result. Never hand a credential to the
  service yourself: pytest prints the arguments of the function a failure is raised in (every
  function's with `--tb=long`), so a failure inside the service would print the password or the
  access token PESU just issued. CI hides a secret only when it is printed exactly as stored, and
  the token is no secret. The fixture reads the variables itself and, if the service raises, fails
  naming only the error's class, outside its `except` block, so none of the service's functions are
  in the traceback. `tests/unit/test_live_authenticate.py` proves it with marker credentials, checks
  which credentials it sends, and fails if a file in `tests/functional/` reads an environment
  variable. The integration tests put the `TEST_*` credentials in their request body: `TestClient`
  turns any error in the app into a response, so none of the app's functions are in their
  tracebacks. `--showlocals` would still print a test's own variables, those request bodies
  included: never run the live tests with it.
- **The shape test** (`tests/functional/test_upstream_shape_functional.py`, the
  `check_upstream_shape` fixture) logs in once and compares the shape of PESU's login and profile
  responses (every key path and its JSON type, never a value) with the fixture payloads'. It fails
  when a field the models in `app/models/upstream.py` read is missing or has another type (a `null`
  or `""` from PESU matches any type), when a response could not be read, or when `PESUAcademy`
  raised. Every other difference is printed under the test (`-s`) without failing. Its output is key
  paths, type names, statuses and error classes only; a key that is not a plain name prints as
  `<key>`. `tests/unit/test_upstream_shape.py` runs it against a fake PESU whose every value is a
  marker.
- A new profile field needs a `TEST_*` variable named after it, in `.env.example`, `PROFILE_VARIABLES`
  and the test job's `env` in `.github/workflows/ci_checks.yml`; a maintainer adds the secret.

## Fixtures and mocking recipes (copy these)

**The app through `TestClient`.** The lifespan makes no upstream calls, so the real one is safe to
enter. Patch the upstream result per test:

```python
@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


@patch("app.app.pesu_academy.authenticate")
def test_x(mock_authenticate, client):
    mock_authenticate.side_effect = AuthenticationError()
    ...
```

**`PESUAcademy` with PESU mocked.** Use the `pesu` fixture, a `PESUAcademy` on a fresh `collector`
(both in `tests/unit/conftest.py`), and give the `upstream` fixture (which patches
`httpx2.AsyncClient.post`) real responses from `make_response`, in call order:

```python
@pytest.mark.asyncio
async def test_x(pesu, upstream, make_response, login_payload, profile_payload):
    upstream.side_effect = [make_response(json=login_payload), make_response(json=profile_payload)]
    result = await pesu.authenticate("user", "pass", profile=True)
    ...
```

Edit the deep-copied `login_payload` and `profile_payload` per test rather than writing new
payloads; they are shaped like the real responses, with invented values, and include personal
fields (`secrets`) the service must drop, so tests can prove it does.

**What goes over the wire.** The `wire` fixture replaces `httpx2.AsyncClient` with real clients on a
recording `MockTransport`, so headers, multipart encoding, timeouts and redirect handling run for
real. Route each URL to a callable returning a response or an exception, then inspect
`wire.requests`, `wire.client_options` and the decoded `multipart_fields(request)`. Use it for
anything about the request itself (`test_the_login_request_on_the_wire`,
`test_a_redirect_is_not_followed`), and through the whole app in `tests/unit/test_authenticate_flow.py`,
whose `collector` fixture also swaps `app.app.pesu_academy._metrics`.

**Fresh metrics per test.** The collector is a module singleton, so asserting absolute counts on it
is order-dependent (and the forced ordering hides that locally):
`monkeypatch.setattr("app.app.metrics", MetricsCollector())`.

**METRICS_TOKEN.** The autouse fixture sets `app.metrics.auth.METRICS_TOKEN` to `None`. A test that
needs protection sets it: `monkeypatch.setattr("app.metrics.auth.METRICS_TOKEN", metrics_token)`.

**Rate limits, the circuit breakers and the bulkhead.** The autouse `_fresh_limits` fixture
(`tests/conftest.py`) turns both rate limiters off, sets `app.ratelimit.TRUSTED_PROXIES` to 0, and
gives `app.app.pesu_academy` new breakers (made by `_new_breaker`, so they still report to the
gauge) and a new bulkhead for every test, with both `upstream_circuit_state` series back at 0.
Without it, failures in one test would open the shared circuits for the next, repeated 401s would
lock the test usernames, and the bulkhead's semaphore would be bound to another test's event loop.
A test that needs a limit installs its own, and reads the client from `X-Forwarded-For` as the
hosted environments do.
`hosted_proxies`, `forwarded_for` and `clock` are in `tests/unit/conftest.py`; `client` and
`collector` are each test file's own. In `tests/unit/test_authenticate_flow.py`, whose `client` runs
the app with a fresh collector, the `ip_limit` fixture (2 requests a minute) is built like this, and
`failure_limit` (2 failed logins) the same way:

```python
@pytest.fixture
def ip_limit(monkeypatch, hosted_proxies):
    limiter = SlidingWindowLimiter(2, 60)
    monkeypatch.setattr("app.app.ip_rate_limiter", limiter)
    monkeypatch.setattr("app.ratelimit.TRUSTED_PROXIES", hosted_proxies)
    return limiter


def test_x(client, pesu_up, ip_limit, forwarded_for):
    response = client.post(
        "/authenticate", json={"username": "user", "password": "pass"}, headers=forwarded_for("198.51.100.20")
    )
    ...
```

For `PESUAcademy` itself, as in `tests/unit/test_pesu_resilience.py`, build it on the `collector`
fixture (a plain `MetricsCollector`) with the breakers and the bulkhead the test needs (any not
passed is the default; give a profile breaker `error=ProfileUnavailableError`, as `_new_breaker`
does), and move the fake `clock` instead of sleeping:

```python
@pytest.mark.asyncio
async def test_x(collector, upstream, clock):
    pesu = PESUAcademy(
        collector,
        login_breaker=CircuitBreaker(1, 30.0, clock=clock),
        profile_breaker=CircuitBreaker(1, 30.0, clock=clock, error=ProfileUnavailableError),
        bulkhead=Bulkhead(permits=1, wait_seconds=0.01),
    )
    ...
    clock.now += 30.0  # the cool-down has passed
```

Hold a login in its slot with an `asyncio.Event` in the `upstream` side effect, as
`test_the_bulkhead_caps_concurrent_logins` does.

**OpenAPI schema.** Reset the cache around generation: `app.openapi_schema = None` (see
`tests/unit/test_openapi_docs.py`).

**Throwaway routes.** To test the unhandled-exception path, tests mount an `APIRouter` with
`include_in_schema=False` onto the real app at import time (`tests/unit/test_metrics_endpoints.py`).
Reuse that pattern; keep the route out of the schema so the OpenAPI and contract tests stay valid.

**Logs.** Use `caplog` (`with caplog.at_level("DEBUG"):`) to assert what was logged, and what was
**not**: no password, no access token, none of the `secrets` values.

**Async and cancellation.** Mark coroutine tests `@pytest.mark.asyncio` (strict mode). Hold a
coroutine at a known await with `asyncio.Event`s, cancel it with `task.cancel()`, and assert the
cleanup (`test_a_cancellation_during_the_close_still_closes`).

## Style the maintainers ask for

- Every constant a test file uses lives in a `conftest.py` and reaches tests through fixtures
  (parametrized fixtures where a `parametrize` list would need one), as `tests/unit/conftest.py` does.
- No `# --- Section ---` marker comments in test files.
- Put assertions about an exception after its `with pytest.raises(...) as exc_info:` block, never
  inside it, where they do not run.
- Tests are linted by ruff like the rest of the code, except that annotations and docstrings are not
  required (`ANN` and `D1` are ignored under `tests/`).
- File and function names start with `test_` (the `name-tests-test` hook); name tests for the
  behaviour: `test_a_redirect_is_not_followed`, not `test_login_3`. The hook rejects any other
  module under `tests/`, so a helper shared between files goes in a `conftest.py`, behind a fixture.
- mypy checks the code in `tests/` without asking for annotations. Send a deliberately invalid value
  through a model's `model_validate({...})` rather than its constructor, whose arguments are typed;
  assert that an optional value, such as an error's `detail`, is not `None` before looking inside
  it; and `cast` a stand-in to the type it replaces, as `fake_request()` in
  `tests/unit/test_request_id.py` does.

## What a change needs

- A regression test that fails before a bug fix and passes after.
- Tests for every new line and branch: the gate is 100% line and branch coverage.
- Metric assertions when a code path records metrics (`tests/unit/test_metrics_instrumentation.py`
  asserts the upstream and client metrics path by path).
- The OpenAPI and contract tests pass unchanged for a new route; they fail if its docs are missing
  (see `.agents/pesudev-skills/auth/docs/api-contract.md`).
- `openapi.json` is regenerated when the schema changes, or `test_the_committed_schema_is_current`
  fails.
- `tests/unit/test_docs.py` passes: a new error class, CLI option or environment variable must be
  in the tables in `docs/`, a new error code in the README's "Errors" table too, and every path a
  `docs/` page names must exist.
- A new error class has its code in `ERROR_CODES` in `tests/unit/conftest.py`
  (`tests/unit/test_error_codes.py` fails without it). An entry there is only ever added: a test
  that fails because a code changed has found a breaking change, so do not edit the entry to pass
  it.
- A live test (`secret_required`) only when behaviour depends on PESU's real responses, and never
  with assertions on personal values other than those supplied in `TEST_*` variables.

A bad `PESU_AUTH_*` rate-limit value in the shell or in `.env` (which `load_dotenv()` loads) makes
every test error at collection, because `app/ratelimit.py` reads the settings at import: unset it.

## CI

The *CI Checks* workflow (`.github/workflows/ci_checks.yml`) runs the hooks in its *Pre-commit
hooks* job with `SKIP=pytest` and `--hook-stage manual`, and the tests in *Test suite & coverage*
(`uv sync --locked --all-groups`, then `scripts/run_tests.py`). The `TEST_*` secrets reach that job
on PRs other than Dependabot's, in the merge queue and on pushes to `dev`.
`tests/unit/test_sync_agents.py` compares the committed `.github/agents/` with the submodule, and
skips that one test when the submodule is not checked out.
`tests/unit/test_export_openapi.py` compares `openapi.json` with the app's schema, and never skips.
See `.agents/pesudev-skills/auth/docs/ci-cd.md`.
