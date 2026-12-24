# Security

pesu-auth handles university credentials for every caller. A leak here is a leak of students'
PESU accounts. Treat every change to request handling, logging, upstream code or response parsing as
security relevant.

## What is sensitive

| Data                                                                                        | Where it appears                                                          | Rule                                                                                                                                                                                                                                   |
| ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Passwords                                                                                   | request body, the login request                                           | Never logged, stored, echoed, or put in an exception message, a `detail` or a metric                                                                                                                                                   |
| PESU's access token                                                                         | login response, the profile request's `Authorization`                     | Never logged or returned. `LoginResponse.access_token` has `repr=False`; never log the parsed login or the request headers                                                                                                             |
| Usernames (SRN/PRN/email/phone)                                                             | logs (`user=...`), exception `detail`                                     | Logged at INFO by design; do not add new places beyond logs                                                                                                                                                                            |
| Profile data (name, email, mobile, gender, date of birth, ...)                              | response, logs                                                            | Logged at INFO by design, so a login can be traced to what PESU returned: the profile (`app/pesu.py`) and the auth result (`app/app.py`). Every field is treated alike. Not a defect; do not remove or redact it                       |
| The rest of PESU's responses (photo, blood group, addresses, parents' details, marks, CGPA) | upstream responses only                                                   | Never kept: `app/models/upstream.py` declares only the fields the service returns, so the rest is dropped while parsing. Never add a field the API does not return                                                                     |
| Client IP addresses, and the usernames of failed logins                                     | `X-Forwarded-For` and the peer address; the rate limiters' keys in memory | Personal data. Used only as rate-limit keys (`app/ratelimit.py`): held in memory for the limit's window, at most 10,000 of each, lost on restart. An IP address is never logged, returned, put in a `detail` or used as a metric label |
| `METRICS_TOKEN`                                                                             | environment                                                               | Never logged; compared with `secrets.compare_digest` on bytes                                                                                                                                                                          |
| `TEST_*` credentials and profile values                                                     | `.env`, CI secrets                                                        | Never printed, committed, pasted into PRs, issues or logs, and never given to Copilot's cloud agent (the repo's `copilot` environment or `copilot-setup-steps.yml`)                                                                    |

## Threats and the controls that address them

- **Credential exposure in logs.** The validation handler logs only `type`, `loc`, `msg` of each
  error, never `input` (which is the whole body for a missing field). Any new handler or log line must
  follow the same rule. Test it with `caplog`: assert the password string is absent.
- **Personal data in parse errors.** A pydantic `ValidationError` quotes its input, which for an
  upstream response is personal data. It is never logged or chained: log
  `_validation_failure_summary(e)` and raise with `from None`. Unexpected fields are logged by PESU's
  name for them (`STUDENT_INFO.SRN`), never by value.
- **Log injection.** The username is logged, so `RequestModel` rejects one with line breaks or other
  invisible characters, and the one value from PESU logged on its own (an unknown campus name) is
  logged with `!r`. Keep both.
- **Session mixing.** Each login uses its own `httpx2.AsyncClient`, created for it and closed
  afterwards. Never share a client, a token or any state between requests.
- **Credential redirection.** Redirects are not followed, so a redirect in front of PESU cannot send
  the login form, password included, anywhere else.
- **Timing attacks on the metrics token.** `secrets.compare_digest` on bytes (header latin-1,
  configured token utf-8 surrogateescape). Do not replace with `==`, and do not compare `str`s
  (non-ASCII input would raise and become a 500).
- **Metric label cardinality (memory DoS).** Labels are clamped to closed sets; see
  `.agents/pesudev-skills/auth/docs/metrics.md`.
- **Mass assignment / unexpected input.** `RequestModel` is strict with `extra="forbid"` and length
  limits on both strings.
- **Information disclosure in errors.** Every error's `message` is fixed text; the specifics go in
  `detail`, which only the log sees. 500s return a generic message. PESU's own error text is never
  forwarded to the caller, and no error echoes the path or body the caller sent.
- **Browser-side issues.** Every response carries `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer` and `X-Frame-Options: DENY`; `/authenticate` and `/health`
  also carry `Cache-Control: no-store`. The API Explorer never stores a token in browser storage.
- **Cross-origin browser calls.** pesu-auth sends no CORS headers, on purpose (pesu-dev/auth#195).
  `/authenticate` takes a PESU password: if any site could call it from a browser, a phishing page
  could collect passwords and check them through pesu-auth in one step. Callers use their own
  backend, which CORS does not affect (README, "Calling pesu-auth from a web app"). A cross-origin
  preflight `OPTIONS` gets the standard `405`. A request that skips the preflight (a plain-text,
  form or multipart body, or none with no `Content-Type`) gets a `400` and never reaches PESU,
  because FastAPI parses only JSON bodies (`strict_content_type`, on by default). Adding CORS, or
  anything that lets a non-JSON body reach the route, is a maintainer decision;
  `test_integration_authenticate_sends_no_cors_headers` fails if `/authenticate` sends
  `Access-Control-*` headers on the preflight or on a successful sign-in.
- **Password guessing through pesu-auth.** Anyone could otherwise try passwords against any
  student's account as fast as PESU answers, and PESU could block the one address all of pesu-auth's
  logins come from (pesu-dev/auth#190). `/authenticate` allows 20 requests a minute per client
  address and 5 failed logins (`401`s) per username in 15 minutes, both checked before PESU is
  called. Over the username's limit even the right password gets a `429`, so guessing stops rather
  than slows. Logins still in progress count, so a burst of concurrent guesses cannot get past, and
  usernames are compared after `casefold()`, so changing the case buys nothing. An account's SRN,
  PRN, email and phone number are different usernames, though, each with its own 5 (the README says
  so), and the per-address limit is only per address: a caller with many addresses (an IPv6 /48
  holds 65,536 /64s) gets 20 a minute from each. The per-username limit is what bounds the guesses
  at one account. Accepted trade-off: anyone who knows a username can keep it out of pesu-auth with
  5 failed logins every 15 minutes; the README tells callers that the right password is turned away
  too.
- **Forged client addresses.** The client is the entry of `X-Forwarded-For` that
  `PESU_AUTH_TRUSTED_PROXIES` places from the right (`3` on Render), so entries a client adds on the
  left cannot buy it a fresh limit; `True-Client-IP` and `CF-Connecting-IP` are never trusted. A
  request whose address cannot be read shares the peer's limit. Staging and production refuse to
  start without the setting, so they never key every request by the proxy's address. The
  `change-rate-limits` skill has the evidence and how to measure it again.
- **Rate-limiter memory.** Each limiter remembers at most 10,000 keys, forgetting the one quiet
  longest, and drops the keys whose window has passed as it records new hits. So a flood of
  distinct usernames could make a limiter forget a target's failures, but each one costs the
  attacker a real PESU `401` within their own per-address limit.
- **The circuit breakers as a lever.** If some input made PESU answer `5xx`, a caller could keep a
  circuit open for 30 seconds at a time: the login's, and every login would get a `503`, or the
  profile call's, and every login with the profile would. Only transport failures and `5xx`
  responses count (never a `401`, never our own exceptions), and the per-address limit bounds how
  often one caller can try.
- **Resource exhaustion.** Upstream timeout is 10s; clients are always closed. At most 20 logins talk
  to PESU at once (the bulkhead); after 5 failures of one call in a row, its breaker stops making
  that call for 30 seconds.
- **Container.** The image runs as the unprivileged UID 10001 with root-owned, read-only application
  files; CI checks the UID.
- **Supply chain.** Dependencies are pinned in `uv.lock`, and the Docker build and CI install with
  `uv sync --locked`, which also refuses a lock that no longer matches `pyproject.toml`.
- **Contributors' code on a maintainer's machine.** A pull request's tests run with whatever they
  can reach: `load_dotenv()` in `tests/conftest.py` loads the first `.env` in `tests/` or any
  directory above it, and the GitHub CLI's token and SSH keys are readable. Locally, a maintainer
  runs them only in the throwaway container `review-pull-request` describes.
- **Credentials in test tracebacks.** When a test fails, pytest prints the arguments of the function
  the failure is raised in (every function's with `--tb=long`, and their locals with
  `--showlocals`). A live test that handed the password to the service and failed inside it would
  print the password, from `_login`, or the access token PESU had just issued, from
  `_fetch_profile`. CI logs are public; GitHub hides a secret only when it is printed exactly as
  stored, and the token is no secret. Live tests that call `PESUAcademy` log in through
  `live_authenticate` (`tests/conftest.py`), which reads the `TEST_*` variables itself and fails
  naming only the error's class, outside its `except` block (pesu-dev/auth#283).
  `tests/unit/test_live_authenticate.py` checks it, and fails if a file in `tests/functional/` reads
  an environment variable. The integration tests are safe because `TestClient` turns any error in
  the app into a response, but their own frames hold the credentials they send: `--showlocals` would
  print them, so the live tests never run with it.
- **Write access is the trust boundary.** Contributors push branches to `pesu-dev/auth`, and a
  workflow on any branch, including one the branch itself changes, runs with every secret
  available to the repository: the `TEST_*` credentials CI uses for the live tests, but also
  `RENDER_API_KEY` (the whole Render account), `DOCKER_*` and the organization's `RELEASE_BOT_*`
  (the release bot bypasses the `dev` and `main` rulesets), until those move into deployment
  environments. Grant write access deliberately. *CI Checks* runs with a read-only `GITHUB_TOKEN`
  (plus `packages: write` for the image build) so that a PR's unreviewed code cannot write to the
  repository through it; keep it that way.
- **Agent instructions are reviewed once, in pesu-dev/skills.** What merges there reaches `dev` here
  within minutes with no second approval (`.agents/pesudev-skills/auth/docs/ci-cd.md`, "Submodule
  bumps"), and coding agents follow it with the access of whoever runs them. So `main` there
  requires a code owner's approval, for `auth/` an auth maintainer's; only an admin can skip it.
  Review a change to it like code: a command it tells an agent to run, or a rule it relaxes, takes
  effect for everyone.
- **PR previews.** Render deploys every PR to `https://pesuauth-dev-pr-<n>.onrender.com` with
  pesuauth-dev's environment variables, `METRICS_TOKEN` included, before anyone has reviewed it.
  Never sign in to a preview with your own PESU credentials: the PR's code could log them. Use the
  test account.

## Review checklist for any change

- No new log line, exception message, `detail`, metric label or response field contains a password,
  a token or personal data the service does not already log.
- No new field read from PESU that the API does not return.
- No new unbounded label, unbounded cache, or unbounded loop against upstream; any per-key state, like
  the rate limiters', is capped and expires.
- No IP address in a log line, `detail`, metric label or response, and the client's address comes
  only from `client_ip`.
- No new path to PESU Academy that skips the rate limits, the circuit breakers or the bulkhead.
- New inputs are validated by a strict pydantic model; unknown keys rejected.
- New endpoints: is it safe to leave unauthenticated? `/health` must stay open; anything exposing
  operational data should follow the `METRICS_TOKEN` pattern.
- No `CORSMiddleware`, `Access-Control-*` header or `strict_content_type=False` unless a maintainer
  decided it on an issue ("Cross-origin browser calls" above).
- New dependencies: maintained, widely used, license compatible with MIT, pinned via `uv lock`.
- Secrets are read from the environment, never hard-coded, and never from `.env` in app code (the
  app does not read `.env`).
- A new live test that calls `PESUAcademy` logs in through `live_authenticate`, and no test output
  (a failure message, a printed note, a frame pytest could print) holds a credential, a token or a
  value from PESU's responses.

## Auditing dependencies

```bash
uvx --python 3.14 pip-audit --strict --require-hashes --disable-pip -r <(uv export --frozen --no-dev --no-emit-project)
```

`uv export --frozen` only exports the lock, so `--frozen` is right here. Report findings with the
advisory ID and the fixed version; upgrading follows the `update-dependencies` skill.

## Reporting

Vulnerabilities are reported privately to maintainers (`.github/SECURITY.md`), never in a public
issue or PR. An agent that finds a vulnerability stops, writes the finding in its report to the
human, and does not open a public PR describing it.
