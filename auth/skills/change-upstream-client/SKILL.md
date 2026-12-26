---
name: change-upstream-client
description: Safely change how pesu-auth talks to PESU Academy in app/pesu.py and app/resilience.py - HTTP client creation and closing, timeouts, redirects, cancellation, error mapping, the measurement of each call, the circuit breakers and the bulkhead - without reintroducing connection leaks, shared state between users, lost exceptions or calls to a PESU that is known to be down. Use for any change to the client lifecycle, concurrency, the breakers or the bulkhead, or upstream request handling.
---

# Changing the upstream client

Earlier releases leaked connection pools, mixed sessions between users and let cleanup errors hide
real ones; most of the lines in this part of `app/pesu.py` exist because of one of those. Read "The
upstream client" in `.agents/pesudev-skills/auth/docs/architecture.md`, the flow in
`.agents/pesudev-skills/auth/docs/upstream.md`, and the comments in `app/pesu.py` before editing.

## Invariants you must preserve

1. **One client per login, used by nobody else.** `authenticate` creates the `httpx2.AsyncClient`;
   `_login` and `_fetch_profile` receive it. Never keep a client, a token or a response on `self` or
   at module level, and never prepare anything ahead of a request.
1. **Every client is closed exactly once, on every path**: success, each exception,
   `CancelledError`, and a cancellation arriving *during* the close. The close is
   `await _close_client_quietly(client, self._metrics)` in the `finally` of `authenticate`: a shielded
   task, strong-referenced in `_CLOSE_TASKS`, so it completes even when the request is cancelled.
1. **Cleanup failures never replace the original error.** `_aclose_client` logs and counts a failing
   close (`http_clients_total{event="close_failed"}`); a 401 must stay a 401.
1. **Every upstream request is inside `_upstream_call`** with its operation and that call's own
   breaker (`_upstream_call(self._metrics, "login", self._login_breaker)`, and `"profile_fetch"`
   with `self._profile_breaker`), and the response is appended to the sink, so each call is counted
   and timed exactly once and its status recorded. Cancellation is `cancelled`, never `error`.
1. **`_upstream_call` alone tells a circuit breaker how its call went.** No response
   (`httpx2.HTTPError`) or a status of 500 or more is a failure; any other response, a 401, a
   redirect and PESU's error envelope in an HTTP 200 included, is a success; cancellation and any
   other exception (our own code) record nothing, so no input can trip a breaker through a bug of
   ours.
1. **Every login passes its breakers, then the bulkhead, then its breakers again.** In one `with`,
   `authenticate` enters `self._login_breaker.admit(username)`, yielding `check_login`, and, for a
   login with the profile, `self._profile_breaker.admit(username)`, yielding `check_profile`
   (`nullcontext(_no_check)` without the profile). Then it enters
   `async with self._bulkhead.permit(username):` and calls `check_login()` and `check_profile()`
   before `_authenticate`. The breakers come first so that an open circuit answers at once instead
   of after waiting for a slot, and the profile's is asked before the login is sent, so a login
   whose profile would be refused costs PESU nothing. The checks are repeated because when PESU
   goes down, the logins holding every slot fail together and open a circuit while others wait.
   The login's breaker is asked first, so with both circuits open the answer is
   `UpstreamUnavailableError`. A login without the profile never asks the profile's breaker: it
   is neither turned away by it nor taken as its trial. The slot is held until the client is
   closed, so it caps open connections. A rejected login creates no client.
1. **A trial with no outcome leaves the circuit half-open.** `admit`'s `finally` clears the trial
   flag however the trial ended, so a cancelled trial or one the bulkhead turned away cannot keep
   every later request out. Neither can a profile trial whose login is turned away or fails: it
   reports nothing to the profile's breaker, so the next login with the profile becomes the trial.
   A failure reported while the circuit is open (a call that started before it opened) does not
   extend the cool-down.
1. **Each breaker turns requests away with its own error.** `PESUAcademy._new_breaker(operation)`
   builds both: `error=_UNAVAILABLE_ERRORS[operation]` (`UpstreamUnavailableError` for the login,
   `ProfileUnavailableError` for the profile), a `name` for the `detail`, and an `on_change` bound
   to that operation's `upstream_circuit_state` and `upstream_circuit_opened_total`. A new kind of
   call gets its own breaker the same way, never a share of another's: with one shared count, the
   login's successes kept resetting the profile call's failures (pesu-dev/auth#273).
1. **The breakers and the bulkhead are the only state shared between logins**, and they hold no user
   data. They are unsynchronised: every read and write of their state happens with no await in
   between. Never add an await inside `admit` or `record`.
1. **Transport failures map to the step's error.** `httpx2.HTTPError` (timeouts, connection
   failures) is an `UpstreamError` during the login and a `ProfileFetchError` during the profile,
   raised `from e`. `_error_reason` names each class for `upstream_errors_total{operation,reason}`.
1. **Timeout and redirects.** `UPSTREAM_TIMEOUT_SECONDS` (10) bounds how long a caller waits on
   PESU; redirects are not followed. Changing either changes user-visible behaviour and needs a reason
   in the PR.
1. **The resilience constants** in `app/resilience.py` are user-visible too: `FAILURE_THRESHOLD` (5
   failures in a row), `COOL_DOWN_SECONDS` (30), `MAX_CONCURRENT_LOGINS` (20),
   `PERMIT_WAIT_SECONDS` (5, longer than a typical login of about 2.5 seconds plus 0.9 for the
   profile) and `BUSY_RETRY_AFTER_SECONDS` (5). Changing one means changing the numbers in the
   repository's `docs/architecture.md`, `docs/testing.md` (benchmarks), `docs/deployment.md`
   (monitoring) and the README's "Rate limits".
1. **No upstream call outside a request**, so the app and `TestClient(app)` start without network
   access.
1. **Parse failures stay private.** Never log or chain a pydantic `ValidationError` from a PESU
   response; log `_validation_failure_summary(e)` and raise with `from None`.
1. **`http_clients_total` created minus closed is 0 at rest.**

## Testing each path

For every path you touch, write a test that fails if the invariant breaks. Existing examples to
copy, in `tests/unit/test_pesu.py` unless another file is named:

- `test_each_login_gets_its_own_client_and_closes_it`, `test_the_client_is_closed_when_the_login_fails`,
  `test_the_client_is_closed_when_the_profile_fails`: close on success and on each error.
- `test_a_cancelled_profile_fetch_closes_the_client`, `test_a_cancellation_during_the_close_still_closes`:
  cancellation at each await, including during cleanup.
- `test_concurrent_logins_do_not_share_anything`: two logins in flight at once.
- `test_one_client_per_login_with_a_timeout_and_no_redirects`, `test_a_redirect_is_not_followed`,
  `test_a_timeout_is_an_upstream_error`, `test_the_login_request_on_the_wire`: through the `wire`
  fixture, so the real client builds and sends each request.
- `tests/unit/test_metrics_instrumentation.py`: the upstream and client metrics path by path.
- `test_the_breakers_count_only_missing_responses_and_5xx_as_failures`,
  `test_an_ending_that_says_nothing_about_pesu_is_not_reported`,
  `test_an_open_circuit_sends_nothing_and_opens_no_client`, `test_the_bulkhead_caps_concurrent_logins`
  and `test_logins_waiting_for_a_slot_are_turned_away_once_the_circuit_opens`, in
  `tests/unit/test_pesu_resilience.py`: the breakers and the bulkhead through `PESUAcademy`.
- `test_profile_calls_failing_together_open_only_the_profile_circuit`,
  `test_profile_failures_open_its_circuit_while_the_logins_between_them_succeed`,
  `test_a_login_without_the_profile_leaves_the_profile_circuit_alone`,
  `test_profile_logins_waiting_for_a_slot_are_turned_away_once_the_profile_circuit_opens` and
  `test_each_gauge_follows_its_own_breaker`, in the same file: each call's breaker on its own.
- `tests/unit/test_resilience.py`: the breaker and the bulkhead on their own, on the `clock` fixture.

Technique: the `upstream` fixture (patches `post`) or the `wire` fixture (a real client on a mock
transport), `make_response` for real `httpx2.Response`s, `asyncio.Event`s to hold a coroutine at a
known await, `task.cancel()` to cancel there, then assert the `http_clients_total` created and closed
counts on a fresh collector.

## Verifying for real

```bash
uv run python scripts/run_tests.py
uv run pytest -m secret_required -v                  # once, with credentials
uv run python -m app.app                             # then, in another shell:
curl -s "localhost:5000/metrics?fmt=json" | python -m json.tool | grep -A3 httpClients
curl -s "localhost:5000/metrics?fmt=json" | python -m json.tool | grep -A2 upstreamCircuitState
```

After some logins and at rest, `created - closed` must be **0**, and both keys of
`upstreamCircuitState` (`login`, `profile_fetch`) **0**. Stop the server with Ctrl+C and check the
log shows a clean shutdown with no "Task was destroyed" or "Unclosed client" warnings. For load
behaviour, run the `benchmark` skill with `--parallel` against the local server (small request
counts: it logs in to PESU for real) and check the client counts again.
