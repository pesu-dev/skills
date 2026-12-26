---
name: diagnose-production
description: Investigate pesu-auth problems in production or staging - errors, latency, wrong data, outages - using status pages, the deployed version, /metrics accounting and upstream counters, and reproduction, to separate PESU Academy outages and API changes from our bugs and Render issues. Read-only; ends with a recommended fix task. Use when users report failures or monitoring shows trouble.
---

# Diagnosing production and staging

| Environment | URL                                 | Status page                            |
| ----------- | ----------------------------------- | -------------------------------------- |
| Production  | `https://pesuauth.onrender.com`     | `https://xzlk85cp.status.cron-job.org` |
| Staging     | `https://pesuauth-dev.onrender.com` | `https://6ns95sgb.status.cron-job.org` |

Nothing keeps pesu-auth's counters over time: `/metrics` (step 2) has only the counts since the
service last started, and anything older is only in the service's logs on Render (ask a maintainer).
Both run on Render's free tier in Singapore: a cold start after idling takes tens of seconds, and
restarts reset all counters.

## 1. Establish facts

```bash
curl -s -w "\n%{http_code} %{time_total}s\n" https://pesuauth.onrender.com/health      # version and environment
curl -s -w "\n%{http_code} %{time_total}s\n" https://pesuauth-dev.onrender.com/health
gh run list --repo pesu-dev/auth --workflow deploy_prod.yml --limit 3      # recent releases
gh run list --repo pesu-dev/auth --workflow deploy_staging.yml --limit 3   # recent staging deploys
git log --oneline origin/main -10                                          # what is in production
```

`main` is moved to a commit only after it is released, so `origin/main` is what production runs
unless a release failed after its deploy (check the latest Deploy to Production run).

`/health` reports the running `version` and its `environment`: `production` on pesuauth and `staging`
on pesuauth-dev. `development` there means `PESU_AUTH_ENVIRONMENT` is not set on that Render
service. A PR preview (`https://pesuauth-dev-pr-<n>.onrender.com`) also reports `staging`, because it
copies pesuauth-dev's environment variables: check the host before trusting `environment`.

## 2. Read the metrics

```bash
curl -s "https://pesuauth.onrender.com/metrics?fmt=json" | python -m json.tool
```

If it answers 401, `METRICS_TOKEN` is set on the service; use a token only if the human provided one
(`-H "Authorization: Bearer <token>"`), and never print it.

Reading guide (every family is defined in the repository's `docs/metrics.md`):

| Look at                                                           | Meaning                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ----------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `uptimeSeconds`, `startTimeSeconds`                               | Recent restart? Counters start from zero at each restart. `build` has the version and environment they come from                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `failuresByFault.server` vs `.client`                             | Our or upstream faults (5xx, the breakers' and the bulkhead's `503`s included) vs caller mistakes (4xx, `429`s included)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `errorsByType`                                                    | Which exception: `AuthenticationError` (wrong passwords, normal), `UpstreamError` (the login failed upstream, 502), `ProfileFetchError` (the profile failed upstream, 502), `ProfileParseError` (PESU's API changed, 422), `RateLimitError` (429: a client or a username reached its limit; a few are normal, a burst is guessing or a busy app), `UpstreamUnavailableError` (503: the login's circuit breaker is open, PESU has been failing), `ProfileUnavailableError` (503: the profile call's is open; logins without the profile still work), `ServerBusyError` (503: 20 logins already in progress, PESU slow or a burst), `RouteNotFoundError`/`MethodNotAllowedError` (scanners), other names (our bug, 500) |
| `profileParseErrors`                                              | `response_structure`, `missing_field`, `unexpected_value`: PESU's API changed → `update-scraper`. `unknown_campus_code`: a new campus or campus name                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `rateLimited`                                                     | Which limit the `429`s come from: `ip` (one address, which a campus network or another app's server can share), `failed_logins` (wrong passwords for one username) or `logins_in_progress` (too many at once for one username)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `upstream.<op>`: `errorsByReason`, `responsesByStatus`, `latency` | PESU down, erroring or slow; compare with our overall `latency`. `errorsByReason` says why calls failed: `connect_timeout`, `response_timeout`, `connection_failed`, `connection_lost`, or `other` (an answer that could not be decoded, or our bug: see the log). A `5xx` is an answer, so it is in `responsesByStatus` only                                                                                                                                                                                                                                                                                                                                                                                         |
| `authenticationResults`                                           | Login success rate; a sudden drop to about 0 with correct users → PESU's login changed or is down                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `authenticationLatency`                                           | How long successful logins take, without (`false`) and with (`true`) the profile: `p50Seconds`, `p95Seconds`, `p99Seconds`. Estimates since the last restart, our monitors' logins included; below about a hundred logins the 99th is just the slowest one                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `httpClients.created - closed`                                    | Should be 0 at rest; climbing means a client leak (our bug)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `requestsInFlight`                                                | Stuck requests if it stays high                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `upstreamCircuitState`                                            | One state per call, `login` and `profile_fetch`: `0` closed, `1` half-open (one login let through as a trial), `2` open (no such calls for 30 seconds). Each changes only when a request asks its breaker, so it reads `2` after the cool-down until the next such request                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `upstreamCircuitOpened`                                           | How often each circuit has opened since the last restart. Above `0`, PESU was failing at some point, even if the state is `0` again                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |

To see what happened in the last few minutes rather than since the restart, save two JSON reads and
compare them: subtract the counters, and for percentiles the buckets, never the percentiles
themselves ("Reading percentiles" in the repository's `docs/metrics.md` has the command). Both reads
need the same `startTimeSeconds`.

Check the accounting invariants (`.agents/pesudev-skills/auth/docs/metrics.md`); if they are
violated, the metrics code itself has a bug.

## 3. Reproduce

- Against staging or a local instance (`run-locally`), with the test account, a handful of requests.
  The rate limits apply: never send the test account a wrong password (five lock it out of that
  instance for up to 15 minutes), use a made-up username for failing logins, and stay under 20
  requests a minute. A `429` while reproducing is pesu-auth's own limit, not the bug.
- Check whether PESU itself works: can the test account sign in to PESU Academy (a human, in the
  app or the browser), or through a local instance?
- Check whether the failing behaviour exists on `origin/dev` (staging) and on the production commit.

## 4. Conclude

| Evidence                                                                                              | Cause                                                         | Next step                                                                                                                            |
| ----------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Upstream errors or timeouts, PESU unreachable                                                         | PESU outage                                                   | Report; nothing to change; monitor                                                                                                   |
| `503`s with `UpstreamUnavailableError` and `upstreamCircuitState.login` `2`                           | PESU outage; the login's breaker is working                   | Report; nothing to change; monitor                                                                                                   |
| `ProfileUnavailableError`s, `upstreamCircuitState.profile_fetch` `2`, logins without the profile work | PESU's profile call failing; its breaker is working           | Report; nothing to change; monitor                                                                                                   |
| `429`s for a legitimate app that sends many logins from one address, `rateLimited.ip` rising          | The per-IP limit is too low for it                            | A maintainer decides whether to raise `PESU_AUTH_IP_RATE_LIMIT` on that service, which raises it for every client; no release needed |
| Every client gets `429`s together, as if they shared one address                                      | `PESU_AUTH_TRUSTED_PROXIES` no longer matches the proxy chain | Measure it again (`change-rate-limits`); a maintainer sets it                                                                        |
| A deploy fails with `PESU_AUTH_TRUSTED_PROXIES must be set in ...`                                    | Render setting                                                | A maintainer sets `PESU_AUTH_TRUSTED_PROXIES` (`3`) on that service                                                                  |
| Parse errors, `missing_field`/`unexpected_value` counts, 502s or 401s for valid users, PESU reachable | PESU changed its API                                          | `update-scraper` task                                                                                                                |
| Started with a deploy; reproducible locally on that commit                                            | Our regression                                                | `fix-bug` task; recommend maintainers consider a revert                                                                              |
| Slow first request, then fine                                                                         | Render cold start                                             | Expected on free tier                                                                                                                |
| A deploy fails with `PESU_AUTH_ENVIRONMENT must be ...`, or `/health` reports the wrong `environment` | Render setting                                                | A maintainer sets `PESU_AUTH_ENVIRONMENT` on that service                                                                            |
| Client counts climbing, memory growth                                                                 | Leak                                                          | `change-upstream-client` / `fix-bug`                                                                                                 |

## Report

Timeline, environment and version, evidence (metric values, status codes), cause with confidence,
recommended next step. Never trigger deploys, rollbacks or config changes, and never include tokens
or personal data.
