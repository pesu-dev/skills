---
name: change-rate-limits
description: Safely change pesu-auth's rate limits on /authenticate - the per-IP limit, the per-username limit on failed logins, their PESU_AUTH_* settings, and how the client's IP address is found behind Render's proxies - without letting a forged X-Forwarded-For buy fresh guesses, logging an IP address, or growing memory without bound. Use for any change to app/ratelimit.py, to the limit checks in the /authenticate route, or to PESU_AUTH_TRUSTED_PROXIES.
---

# Changing the rate limits

`/authenticate` takes a student's PESU password, so without limits anyone could guess passwords
through pesu-auth as fast as PESU answers, and PESU could block the one address every login comes
from (pesu-dev/auth#190). Read "Rate limits" and "Finding the client's address" in the repository's
`docs/architecture.md`, the README's "Rate limits" section, and the comments in `app/ratelimit.py`
before editing. Values a deployment can change are settings (`add-configuration`); the circuit
breakers and the bulkhead are in `change-upstream-client`.

## Where things are

| What                                    | Where                                                                                                                                                           |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The per-IP limit                        | `SlidingWindowLimiter` in `app/ratelimit.py`; the singleton `ip_rate_limiter` in `app/app.py`                                                                   |
| The per-username limit on failed logins | `FailedLoginLimiter.attempt` in `app/ratelimit.py`; the singleton `username_failure_limiter` in `app/app.py`                                                    |
| The client's address                    | `client_ip(request)` and `_bucket` in `app/ratelimit.py`, reading `TRUSTED_PROXIES` at call time                                                                |
| The settings                            | `_whole_number`, which reads the five settings into module constants in `app/ratelimit.py`; `require_trusted_proxies`, called from the lifespan in `app/app.py` |
| Where the route checks them             | `authenticate` in `app/app.py`: the IP limit, then `with username_failure_limiter.attempt(username):` around `pesu_academy.authenticate`                        |
| The error                               | `RateLimitError` (429) in `app/exceptions/limits.py`; `_retry_after_header` builds `Retry-After`                                                                |

The defaults: 20 requests a minute per client address, and 5 failed logins per username in 15
minutes. `MAX_KEYS` (10,000) caps the keys each limiter remembers.

## Invariants you must preserve

1. **Both limits are checked before anything reaches PESU Academy**, the IP limit first, and
   **inside the route's `try`**, after `authentication_requests_total` is counted. So a 429 counts
   as a failed authentication, in `errors_total{type="RateLimitError"}` and, by the `limit` the
   error carries (`ip`, `failed_logins`, `logins_in_progress`), in `rate_limited_total{limit}`, and
   `sum(authenticationResults) == authentication.total` still holds. A request that fails validation
   (a 400) never reaches the route, so it uses none of the limit.
1. **The client's address comes from `client_ip(request)` only.** With `PESU_AUTH_TRUSTED_PROXIES`
   at N, it is the Nth entry from the right of every `X-Forwarded-For` header joined in order: each
   trusted proxy appends the address it was connected from, so that entry was written by the
   outermost of them, and anything further left came from the client. Never key on the leftmost
   entry, `True-Client-IP` or `CF-Connecting-IP`. With too few entries, or an entry that is not an
   IP address, the peer is the key: such requests share one limit rather than each getting their
   own. IPv6 is limited by its /64 (one host usually has a whole /64), and IPv4-mapped IPv6 as the
   IPv4 address.
1. **An IP address is personal data.** It is a limiter key and nothing else: never logged, returned,
   put in an exception's `detail` or used as a metric label. The `detail` names the username and
   which limit was reached.
1. **Memory stays bounded.** Each limiter remembers at most `MAX_KEYS` keys and forgets the one quiet
   longest past that; a key whose last hit is a window old no longer counts and is dropped the next
   time its limiter counts a hit. The in-flight counts of `FailedLoginLimiter` exist only while a
   login runs.
1. **A turned-away request is not counted**, so a client that keeps sending still gets back in as
   its hits age out of the window.
1. **`Retry-After` is whole seconds, rounded up, and at least 1** (`_retry_after_header`), so a
   caller who waits that long is not turned away again.
1. **Only a rejected password counts as a failed login.** `AuthenticationError` records a failure; a
   success clears the username's failures; any other ending (a 502, a 503, cancellation) neither
   counts nor clears. Logins still in progress count against the limit, so a burst of concurrent
   guesses cannot all get through before the first fails. Usernames are compared after `casefold()`;
   an account's SRN, PRN, email and phone number are still different usernames, each with its own
   limit, as the README says.
   The log says "Too many failed logins" when the failures alone reach the limit, and "Too many
   logins in progress" when logins in progress make up the rest, and `rate_limited_total` tells them
   apart the same way; the caller gets the same 429. A new limit adds its name to `RateLimit` in
   `app/exceptions/limits.py`.
1. **The state is per process and unsynchronised.** Every read and write of a limiter happens with no
   `await` in between, so tasks on the event loop cannot interleave inside one. Never add an `await`
   inside a limiter.
1. **Settings are read once, at import**, each with a literal `os.environ.get("PESU_AUTH_...")`
   (`tests/unit/test_docs.py` finds them that way) through `_whole_number`, because the singletons in
   `app/app.py` are built from them. A bad value raises `ValueError` at import: the app exits with
   code 1, and every test errors at collection. `PESU_AUTH_TRUSTED_PROXIES` unset is allowed in
   development and refused in staging and production by `require_trusted_proxies` in the lifespan
   (uvicorn exits with code 3), so a hosted environment can never fall back to keying every request
   by the proxy's address.

## The proxy count on Render

Both Render services need `PESU_AUTH_TRUSTED_PROXIES=3`. It was measured on a PR preview for
pesu-dev/auth#272 with a temporary echo route:

- `X-Forwarded-For` arrives as `<client>, <cloudflare-edge>, <render-private 10.x>`, and the peer is
  that same 10.x address, so the client is the third entry from the right;
- a forged `X-Forwarded-For` only adds entries on the left;
- a forged `True-Client-IP` is overwritten, and a forged `CF-Connecting-IP` gets a 403 from
  Cloudflare.

If the hosting or CDN changes, or every client starts sharing one limit, measure again before
changing N:

1. On a branch, add a temporary route with `include_in_schema=False` that returns, and does not log,
   `request.headers.getlist("x-forwarded-for")`, `True-Client-IP`, `CF-Connecting-IP`, `Forwarded`
   and `request.client.host`, with one test so the hooks pass.
1. Open the pull request as a draft, so Render builds its preview
   (`https://pesuauth-dev-pr-<n>.onrender.com`). Call the route plainly, with a forged
   `X-Forwarded-For: 203.0.113.7`, and with a forged chain plus forged `True-Client-IP` and
   `CF-Connecting-IP`.
1. N is the position, from the right, that holds the caller's real address in every case. Record the
   results in the pull request with the address replaced by `<client-ip>`.
1. Drop the temporary commit before the pull request leaves draft, and hand the new value to a
   maintainer for both Render services (`add-configuration`, step 4).

## Testing

`_fresh_limits` (autouse, `tests/conftest.py`) gives every test limiters that are turned off and sets
`app.ratelimit.TRUSTED_PROXIES` to 0, so tests that need a limit install their own:

- `tests/unit/test_ratelimit.py`: the limiters, `client_ip` and the settings on their own, on the
  `clock` fixture (a fake monotonic clock, moved by adding to `clock.now`) instead of sleeping.
- `tests/unit/test_authenticate_flow.py`: through the app, with the `ip_limit` and `failure_limit`
  fixtures, and `forwarded_for(client_address, forged)` (from `tests/unit/conftest.py`) to build the
  header the hosted environments would send.

For a change, prove each invariant you touch: a forged entry does not give a client a new limit
(`test_forged_entries_do_not_give_a_client_a_new_limit`), the address never reaches the log
(`test_a_client_over_its_limit_gets_a_429_without_reaching_pesu`), the right password is turned away
while a username is locked, and the documented 429 still matches a real response
(`tests/unit/test_openapi_docs.py`, `tests/unit/test_openapi_contract.py`).

## Verifying

- `uv run python scripts/run_tests.py`, then
  `uv run pre-commit run --all-files --hook-stage manual`.

- Locally, with a made-up username, never the `TEST_*` account (two PESU calls):

  ```bash
  PESU_AUTH_USERNAME_FAILURE_LIMIT=2 uv run python -m app.app   # then, in another shell, three times:
  curl -s -i -X POST localhost:5000/authenticate -H 'Content-Type: application/json' \
    -d '{"username": "ratelimitcheck", "password": "wrong"}' | grep -iE "^HTTP|retry-after"
  ```

  401, 401, then 429 with `Retry-After` close to 900.

- After the merge, on staging, a maintainer or an agent with permission can repeat the check
  pesu-dev/auth#272 used: five wrong passwords for a made-up username, then a 429 with `Retry-After`
  close to 900; more requests for that username with different forged `X-Forwarded-For` headers all
  get 429; and, sent within the same minute, the 21st request from one address gets a 429 with
  `Retry-After` of at most 60. Only the five failures reach PESU.

## Never

- Send a wrong password for the `TEST_*` account: five lock it out of that instance for up to 15
  minutes.
- Change a hosted environment's limits or `PESU_AUTH_TRUSTED_PROXIES` yourself: a maintainer sets
  the Render variables.
- Log, return or label an IP address, or key a limit on anything but `client_ip`.
- Turn a limit off or loosen it to make a test or benchmark pass: turn it off only in that test or
  local run.
