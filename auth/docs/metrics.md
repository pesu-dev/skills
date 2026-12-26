# Metrics

pesu-auth exposes in-process counters at `/metrics`. The repository's `docs/metrics.md` is the full
reference: how collection works, what every family means, the accounting rules, both payload
examples, and protecting and scraping the endpoint. The README section "`/metrics`" covers only the
parameters and responses. This file is the maintainer's view: where each metric is recorded, the
rules they follow, and everything that must change together when one is added.

## Where each metric is recorded

| Layer               | File                        | Records                                                                                                                                                                                                                                                                                      |
| ------------------- | --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| HTTP middleware     | `app/metrics/middleware.py` | `requests_total`, `requests_success_total`, `requests_failed_total`, `responses_total{status}`, `route_requests_total{method,route}`, `failures_total{fault}`, `request_latency_seconds`, `route_latency_seconds{method,route}`, `requests_in_flight`                                        |
| Exception handlers  | `app/app.py`                | `errors_total{type}`, `rate_limited_total{limit}`, `validation_errors_total{field}`                                                                                                                                                                                                          |
| Routes and lifespan | `app/app.py`                | `authentication_requests_total{profile}`, `authentication_results_total{result}`, `authentication_latency_seconds{profile}` (successful logins only), `lifespan_events_total{event}`, `build_info{version,environment}`                                                                      |
| Upstream client     | `app/pesu.py`               | `upstream_*{operation,...}`, `http_clients_total{event}`, `profile_field_filtering_total{enabled}`, `profile_parse_errors_total{reason}`. Each breaker's `on_change` callback (`PESUAcademy._record_circuit_state`) sets `upstream_circuit_state` and counts `upstream_circuit_opened_total` |
| Collector           | `app/metrics/collector.py`  | `process_start_time_seconds` (seeded at construction)                                                                                                                                                                                                                                        |

Record a fact in **exactly one** layer and one family. The middleware and the handlers write to
different families on purpose, so one failed request is one status sample and one error sample.

The Docker image's `HEALTHCHECK` requests `GET /health` from inside the container every 30 seconds
(every second while it starts), and the middleware counts those requests like any other. A container
started from the image therefore shows a steady stream of `/health` requests with no outside
traffic: do not read them as callers.

## Rules

1. **Bounded labels.** A label value must come from a closed set the code controls. Never use a raw
   path, a username, a client's IP address, a request field value, a value from PESU or an exception
   message as a label.
   Caller-controlled input is clamped first: `method_label` (unknown verb → `<other>`), `route_label`
   (unmatched path → `<unmatched>`), `KNOWN_REQUEST_FIELDS` (unknown field → `other`). Unbounded
   labels are a memory DoS on a public endpoint.

1. **Declared labels only.** `MetricsCollector._key` raises `ValueError` if the labels passed do not
   exactly match the family's declared `labels` tuple. Tests will catch a mismatch.

1. **Counters only go up.** The gauges are the exceptions: `requests_in_flight`, decremented in a
   `finally`, `build_info{version,environment}`, always `1` and set in the lifespan, and
   `upstream_circuit_state{operation}` (`0` closed, `1` half-open, `2` open), one series per
   operation, written with `MetricsCollector.set` whenever that operation's breaker changes state.
   It changes only while a request passes that breaker, so after the cool-down it reads `2` until
   the next such request becomes the trial.

1. **Monotonic clock** (`time.perf_counter`) for latency; wall clock only for timestamps.

1. **`/metrics` is read by hand, at random times**, not scraped. A gauge shows only the moment of
   the read, so whatever comes and goes needs a counter as well: `upstream_circuit_opened_total` is
   there because an outage that is over leaves `upstream_circuit_state` at `0`.

1. **Every latency is a histogram** over the same bounds, `LATENCY_BUCKETS` in
   `app/metrics/collector.py`: `_bucket{le}`, `_sum` and `_count`. `observe` adds to the one bucket
   a value falls in, and the cumulative counts Prometheus wants are added up when `/metrics` is
   read. The JSON view adds `p50Seconds`, `p95Seconds` and `p99Seconds`, estimated as Prometheus's
   `histogram_quantile` does. Changing a bound makes the buckets incomparable with those saved
   before.

1. **Unlabelled families are seeded at zero** in `MetricsCollector.__init__`, so they exist from
   the first scrape. A labelled family whose label values are known up front lists its label sets
   in `seeds`, and those series are seeded the same way: `upstream_circuit_state` and
   `upstream_circuit_opened_total` seed one per member of `UPSTREAM_OPERATIONS`, and
   `authentication_latency_seconds` one per value of `profile`.

1. **Accounting invariants must keep holding** (they are how an operator decides whether to trust
   the numbers):

   - `requests.success + requests.failed + requestsInFlight == requests.total` (minus abandoned requests)
   - `sum(responsesByStatus) == requests.success + requests.failed`
   - `sum(errorsByType) == requests.failed` once nothing is in flight: every failure, 404 and 405
     included, is rendered by one of our handlers
   - `sum(authenticationResults) == authentication.total` (minus in-flight)
   - the two `authenticationLatency` counts add up to `authenticationResults.success`
   - `sum(rateLimited) == errorsByType.RateLimitError`
   - `sum(upstream.<operation>.errorsByReason) == upstream.<operation>.error`
   - `http_clients created - closed == 0` at rest: each login closes its own client

   A request a rate limit turns away (`429`) is counted inside the route's `try`, so it is an
   authentication failure and one `errors_total{type="RateLimitError"}`, and the invariants hold.
   `pesu_exception_handler` counts it in `rate_limited_total` too, by the limit the error carries:
   `ip`, `failed_logins` or `logins_in_progress`. It, and a request a breaker or the bulkhead turns
   away (`503`), makes no upstream call and opens no client. The `503`s have no counter of their
   own: `errors_total{type}` is that count.

   A `5xx` from PESU is an answer, so it is in `upstream_responses_total` and not in
   `upstream_errors_total`, though the breakers count both kinds as failures.

## Adding a metric: every place it must appear

1. `app/metrics/collector.py`: a `MetricFamily` constant (`f"{METRIC_PREFIX}<name>_total"` for a
   counter, `_seconds` for a duration), documentation string, type, label names, and `seeds` if the
   label values are known up front; **add it to `FAMILIES`** in render order.
1. Record it at the one right layer (table above): `increment` for a counter, `observe` for a
   histogram, and for a gauge `set` to a value (`upstream_circuit_state`) or `increment` by `±1`
   (`requests_in_flight`).
1. `app/models/metrics.py`: a field on `MetricsModel` (or a nested model) with `title`,
   `description`, `json_schema_extra={"example": ...}`, and populate it in `from_snapshot`, casting
   explicitly (`int(...)`, `float(...)`) because the model is strict.
1. `app/docs/metrics.py`: add it to `_PROMETHEUS_EXAMPLE` (HELP, TYPE, one sample) and
   `_JSON_EXAMPLE`. `test_the_documented_prometheus_example_looks_like_the_real_payload` compares
   families with the real payload. A histogram's sum and counts go in `_LATENCIES`, and `_histogram`
   and `_latency` build both examples from them. Keep the made-up numbers true to the invariants
   above.
1. `docs/metrics.md` in the repository: a row in the right "What each metric means" table (Traffic,
   Failures, Authentication, Upstream, Internals), and the full Prometheus and JSON examples.
   `test_the_metrics_doc_describes_every_family` fails until the row exists. If an accounting rule
   changes, update "How collection works" there.
1. Tests: collector and renderer tests if the family type is new, the instrumentation test for the
   code path, and the JSON key set in `tests/unit/test_metrics_endpoints.py::test_json_format_shape`.
1. `openapi.json`, last, since the model and both examples are in the schema:
   `uv run python scripts/export_openapi.py`.

Renaming or removing a metric, or changing its labels or its shape in the JSON view, breaks
anything that reads `/metrics`: treat it as a breaking change for the PR description even though
it does not require a major version, since `/metrics` is an operator view, not the
`/authenticate` contract. 5.25.0 gave `upstream_circuit_state` its `operation` label and made
`upstreamCircuitState` an object keyed by operation, as a minor (pesu-dev/auth#273).
