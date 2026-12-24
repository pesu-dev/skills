---
name: write-tests
description: Write pesu-auth tests that prove behaviour - choosing the suite, reusing the repo's fixtures for TestClient, PESU Academy mocked by post or on the wire, the fixture payloads, fresh metrics collectors and METRICS_TOKEN, testing errors, logs, metrics, cancellation and live flows - in the style the maintainers ask for. Use whenever adding or changing tests.
---

# Writing tests

Background and full recipes: `.agents/pesudev-skills/auth/docs/testing.md`.

## 1. Pick the suite

| Testing                                                                     | Suite                                                | Network         |
| --------------------------------------------------------------------------- | ---------------------------------------------------- | --------------- |
| A function, model, handler, metric, or a route with `authenticate` patched  | `tests/unit/test_<module_or_concern>.py`             | none (required) |
| What a caller receives, through the whole app, with PESU mocked on the wire | `tests/unit/test_authenticate_flow.py`               | none (required) |
| `PESUAcademy` against the real PESU Academy                                 | `tests/functional/test_authenticate_functional.py`   | live            |
| The fixture payloads against the shape of PESU's real responses             | `tests/functional/test_upstream_shape_functional.py` | live            |
| The whole app including lifespan, against the real PESU Academy             | `tests/integration/test_app_integration.py`          | live            |

Default to unit. Add a live test only when the behaviour depends on PESU's real responses, and mark
it `@pytest.mark.secret_required` if it needs the `TEST_*` credentials. A live test that calls
`PESUAcademy` logs in through the `live_authenticate` fixture (`tests/conftest.py`), never with a
credential it reads itself:

```python
@pytest.mark.secret_required
@pytest.mark.asyncio
async def test_x(live_authenticate, check_live_fields):
    result = await live_authenticate("TEST_EMAIL", profile=True, fields=["name", "prn"])
    check_live_fields(result["profile"], ["name", "prn"])
```

pytest prints the arguments of the function a failure is raised in (every function's with
`--tb=long`), so a test that called `authenticate(username, password)` and failed inside the service
would print the password, or the access token PESU had just issued; CI hides a secret only when it
is printed exactly as stored, and the token is no secret. The fixture reads the variables itself and
fails naming only the error's class, outside its `except` block.
`tests/unit/test_live_authenticate.py` fails if a file in `tests/functional/` reads an environment
variable. An integration test sends the credentials through `TestClient`, which turns any error in
the app into a response, so it may read them into its request body; `--showlocals` would print that
body, so never run the live tests with it.

File and function names start with `test_` (pre-commit enforces it). Name tests for the behaviour:
`test_a_cancelled_profile_fetch_closes_the_client`, not `test_profile_2`. The same hook
(`name-tests-test`) rejects any other module under `tests/`, so a helper shared between test files
goes in a `conftest.py`, behind a fixture; a test file never imports a `conftest.py`.

## 2. Reuse the fixtures

Constants and shared fixtures live in `tests/unit/conftest.py`, and in `tests/conftest.py` when the
live tests use them too: the fixture payloads (`login_payload`, `profile_payload`, `full_profile`,
`secrets`), the live checks and `live_authenticate`. Add new constants there, exposed through
fixtures, never at the top of a test file. Among them: `clock`, a fake monotonic clock to move
instead of sleeping; `forwarded_for`, the `X-Forwarded-For` header the hosted environments send;
and, for tests of `PESUAcademy`, `collector` (a fresh `MetricsCollector`), `pesu` (a `PESUAcademy`
on it), `login_ok` (PESU accepting the login) and `clients` (a function that reads how many HTTP
clients were created and closed). For error classes, `make_error` builds an instance of any of them,
and `exception_class` runs a test once for each. The autouse `_fresh_limits` in `tests/conftest.py`
turns the rate limits off and gives every test new circuit breakers and a new bulkhead; a test of a
limit installs its own (`.agents/pesudev-skills/auth/docs/testing.md`).

```python
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.app import app
from app.exceptions.authentication import AuthenticationError
from app.metrics.collector import MetricsCollector


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("app.app.metrics", MetricsCollector())  # fresh counts per test
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@patch("app.app.pesu_academy.authenticate")
def test_wrong_password_is_a_401_with_the_standard_body(mock_authenticate, client):
    mock_authenticate.side_effect = AuthenticationError(detail="Invalid credentials for user=u.")
    response = client.post("/authenticate", json={"username": "u", "password": "p"})
    assert response.status_code == 401
    body = response.json()
    assert body["status"] is False
    assert body["code"] == "INVALID_CREDENTIALS"
    assert body["message"] == "Invalid username or password, or user does not exist."
    assert "timestamp" in body
```

For `PESUAcademy` directly, use the `pesu` fixture and give the `upstream` fixture real responses
in call order (the login, then the profile):

```python
@pytest.mark.asyncio
async def test_x(pesu, upstream, make_response, login_payload, profile_payload):
    profile_payload["STUDENT_INFO"]["SectionName"] = ""
    upstream.side_effect = [make_response(json=login_payload), make_response(json=profile_payload)]
    result = await pesu.authenticate("user", "pass", profile=True)
    assert result["profile"]["section"] is None
```

Use the `wire` fixture instead of `upstream` when the request itself matters (headers, multipart
fields, timeouts, redirects): it records every request a real client sends. Edit the deep-copied
`login_payload`/`profile_payload` per test; never put real personal data in a fixture.

## 3. What to assert

- **Status and full body** for route tests, not just the status.
- **Errors:** `with pytest.raises(X) as exc_info:` containing only the raising call; assert on
  `exc_info.value` (its `message` and `detail`) afterwards, never inside the block.
- **Nulls:** a field PESU has no value for is present and `None`, not absent.
- **Metrics:** exact series on a fresh collector, e.g.
  `collector.snapshot().value(UPSTREAM_REQUESTS.name, operation="login", outcome="success") == 1`.
- **Logs:** `caplog` for the message you expect, and that secrets are **absent**: the password, the
  access token and the `secrets` fixture values.
- **Cleanup:** `http_clients_total` created equals closed on each path for client code.
- **Docs:** new routes and examples are covered by `tests/unit/test_openapi_docs.py` and
  `tests/unit/test_openapi_contract.py` automatically; do not duplicate those checks.

## 4. Concurrency and cancellation

Use `asyncio.Event` to hold a coroutine at a known await, `asyncio.create_task` to run it,
`task.cancel()` to cancel there, and `pytest.raises(asyncio.CancelledError)` around the `await task`.
Assert state after (client closed, metric recorded). Copy the patterns in `tests/unit/test_pesu.py`
(`*cancel*`, `test_concurrent_logins_do_not_share_anything`).

## 5. Before you finish

- Run the new tests alone and with the suite: `uv run pytest <file> -v`, then `run-tests`.
- Run the mutation check (section 6): each new test fails when the code it covers is broken.
- `--cov-report=term-missing` shows no uncovered line or branch.
- mypy passes (`uv run --all-groups mypy`). It checks test bodies without asking for annotations:
  send a deliberately invalid value through `Model.model_validate({...})` rather than the typed
  constructor, assert an optional value is not `None` before looking inside it, and `cast` a
  stand-in to the type it replaces (`fake_request()` in `tests/unit/test_request_id.py`).

## 6. Mutation check

Coverage shows that a line ran, not that any test would notice it change. For each behaviour the
change adds or fixes, break it in the smallest way a caller would notice, and check that a test
fails:

| The change adds                                                   | Break it by                                                     |
| ----------------------------------------------------------------- | --------------------------------------------------------------- |
| A check or a guard                                                | Deleting it, or inverting its condition                         |
| A fix                                                             | Putting the old line back                                       |
| A boundary                                                        | Moving it by one (`>=` to `>`, a limit of 5 to 6)               |
| A value returned, raised or recorded                              | Returning, raising or recording another (the other error class) |
| Cleanup on a path (a client closed, a slot released, state reset) | Skipping it on that path                                        |

1. Stage or commit the real change, so that `git checkout -- <file>` undoes only a mutation.
1. Make one mutation in the code under test, and run the tests that should catch it:
   `uv run pytest tests/unit -q -x`. A mutation can turn a wait into a hang (a trial never let
   through, a slot never released): a hung test has caught it, but stop the run, and bound that
   test's wait (`async with asyncio.timeout(5):`), so that a real regression fails CI instead of
   stalling it.
1. Undo it with `git checkout -- <file>`; `git diff` must be empty before the next one. Never
   commit a mutation.
1. A mutation that every test survives is a missing test: write it, see it fail on the mutation,
   then undo the mutation and see it pass. Stage the new test before the next mutation.

List each mutation and the test that caught it under "How Has This Been Tested?" in the PR.

## Do not

Make unit tests hit the network; assert absolute counts on the shared `app.app.metrics` without
replacing it; test a mock instead of the code; add `# --- Section ---` markers; put real personal data
in fixtures; use `sleep` for synchronisation; hand a `TEST_*` credential to `PESUAcademy` yourself
instead of using `live_authenticate`; run the live tests with `--showlocals`.
