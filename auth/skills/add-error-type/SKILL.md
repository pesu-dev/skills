---
name: add-error-type
description: Add a new failure mode to pesu-auth as a PESUAcademyError subclass with the right status code, a stable machine-readable code, fixed message, log-only detail, optional headers, OpenAPI documentation, docs/ tables and tests, so it renders the standard error body and is counted in errors_total. Use when a new condition needs its own status or message.
---

# Adding an error type

Error handling rules: `.agents/pesudev-skills/auth/docs/architecture.md` (Error handling) and
`.agents/pesudev-skills/auth/docs/api-contract.md` (statuses and error codes).

## 1. Choose the status

| Situation                                                          | Status                                                                        |
| ------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| The caller sent something wrong that validation cannot express     | 400                                                                           |
| Credentials or a token are wrong or missing                        | 401 (+ `WWW-Authenticate` for token auth)                                     |
| Caller may not do this                                             | 403                                                                           |
| PESU Academy's profile response cannot be parsed (its API changed) | 422 (reserved for this)                                                       |
| A rate limit of ours turned the request away                       | 429: reuse `RateLimitError`                                                   |
| PESU Academy unreachable, or answered with something unexpected    | 502                                                                           |
| We chose not to call PESU Academy now (breaker open, no free slot) | 503: `UpstreamUnavailableError`, `ProfileUnavailableError`, `ServerBusyError` |
| Our bug                                                            | do not add a type; let it reach the 500 handler and fix the bug               |

Changing the status of an existing error is breaking for callers who branch on it, and so is
changing its code.

Choose the code with the status: upper snake case, naming the condition a caller reacts to rather
than our class, and not already in `ErrorCode`. It can never be renamed or reused once released, so
if the request does not name it, say in the PR that you chose it, for a maintainer to confirm.

## 2. Define it

In `app/exceptions/<area>.py` (`authentication.py` for login/profile, `metrics.py` for metrics, or a
new module with a docstring for a new area):

```python
class UpstreamRateLimitedError(PESUAcademyError):
    """Raised when PESU Academy rejects requests for being too frequent."""

    code: ErrorCode = "UPSTREAM_RATE_LIMITED"

    def __init__(
        self,
        message: str = "PESU Academy is rate limiting requests. Please try again later.",
        *,
        detail: str | None = None,
    ) -> None:
        """Initialize the UpstreamRateLimitedError with a custom message, and a detail for the log."""
        super().__init__(message, status_code=502, detail=detail)
```

- Add the code to `ErrorCode` in `app/exceptions/base.py`, and import `ErrorCode` beside
  `PESUAcademyError`. Keep the annotation, and set a code on every class: one that sets none
  inherits its parent's, which `tests/unit/test_error_codes.py` rejects.
- The default message is what a person reads: fixed text, safe to show, no internals, no personal
  data. Raise with the default and put the specifics in `detail=`
  (`detail=f"PESU Academy answered 429 for user={username}."`), which the handler logs and never
  returns.
- This example is PESU rate-limiting pesu-auth, which is PESU failing us: a 502. It is not our own
  `RateLimitError` (429, in `app/exceptions/limits.py`), which a caller gets for reaching one of
  pesu-auth's limits.
- Pass `headers={...}` only when HTTP requires it: `WWW-Authenticate` on a 401, `Retry-After` on a
  429 or a 503. Build `Retry-After` with `_retry_after_header(seconds)` from
  `app/exceptions/limits.py` (whole seconds, rounded up, at least 1), and take the wait as a required
  keyword argument, as `ServerBusyError(retry_after=...)` does.
- No handler change is needed: `pesu_exception_handler` renders any subclass, logs `detail or message` (4xx at WARNING, 5xx with a traceback), and increments `errors_total{type=<class name>}`.

## 3. Raise it

Raise at the point the condition is detected. In `app/pesu.py`, if a metric reason also applies
(like `PROFILE_PARSE_ERRORS`), increment it just before raising, as the `response_structure` parse
error does. When it replaces a pydantic `ValidationError` from PESU's response, raise `from None`.

## 4. Document it

- Add or extend the status in the route's `app/docs/<route>.py` `response_examples`, with
  `model: ErrorResponseModel` and the exact code and default message as the example. If two errors
  share a status, use named `examples` (see the 502 in `app/docs/authenticate.py`).
- README: a row in the "Errors" table with the code and its status, and the route's "Responses"
  table.
- `docs/architecture.md`: a row in the error table with the status and the code, and
  `docs/metrics.md`: the class in the `errors_total{type}` row. `tests/unit/test_docs.py` fails
  without the "Errors" row or the error table's.
- Swagger's list of codes needs nothing: `ErrorResponseModel` builds it from `ErrorCode`.
- A header: in the response's `headers` in `app/docs/<route>.py` (`RETRY_AFTER_HEADER` in
  `app/docs/authenticate.py` is the model), and in the README's "Response headers".
- A status no route answered before: a name in `statusNames` in `app/templates/playground.html`, or
  the API Explorer labels it only "Response".

## 5. Test it

- The class and its code in `ERROR_CODES` in `tests/unit/conftest.py`. The tests in
  `tests/unit/test_error_codes.py` then cover it: the code is its own, and is in the body.
- For an error `/authenticate` documents, the class in the two lists in
  `tests/unit/test_openapi_docs.py`: under its status for
  `test_the_documented_upstream_errors_match_the_exceptions`, which fails on the new example until
  then, and for `test_the_documented_upstream_errors_match_a_real_response`. One that carries
  `Retry-After` goes in `RETRY_AFTER_ERRORS` there too. Until the class is listed, no test notices
  a missing example.
- Unit: the condition raises the new type (`pytest.raises(NewError)`; assert on `exc_info.value`
  after the block).
- Route: through `TestClient` with the upstream patched to raise it; assert status, body
  `{status: False, code, message, timestamp}`, headers, that the `detail` is logged and not
  returned, and `errors_total{type="NewError"}` with a fresh collector.
- `uv run pytest tests/unit/test_error_codes.py tests/unit/test_openapi_docs.py tests/unit/test_openapi_contract.py tests/unit/test_docs.py -q`
  and `uv run --all-groups mypy`, which rejects a code that is not in `ErrorCode`.
- `uv run python scripts/export_openapi.py`, and commit `openapi.json`: the new example and the new
  code, which the schema lists, both change it.
