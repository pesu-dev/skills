---
name: add-metric
description: Add or change a pesu-auth metric - MetricFamily in the registry, recording at the right layer with bounded labels, the JSON MetricsModel view, both documentation examples, the docs/metrics.md row and tests - while keeping the accounting invariants true. Use for any new counter, gauge or histogram, or a change to an existing one.
---

# Adding a metric

Read `.agents/pesudev-skills/auth/docs/metrics.md` (layers, rules, invariants) first.

## 1. Design it

- **Question it answers.** If an existing family already answers it (often `errors_total{type}` or
  `upstream_*`), do not add a second one; one fact, one place.
- **Type.** `counter` (only increases), `gauge` (current value), or `histogram` (latency: buckets,
  `_sum` and `_count` via `observe`). `/metrics` is read by hand now and then, and a gauge shows
  only that moment: count anything that comes and goes.
- **Name.** `pesu_auth_<noun>_total` for counters, `pesu_auth_<noun>_seconds` for durations.
- **Labels.** Only from a closed set the code controls. Write the full set of possible values down.
  If any value can come from a caller or from upstream text, clamp it to a known set with an
  `other` bucket first. Never a username or a client's IP address.
- **Layer.** Middleware (every request), exception handler (error class), route or lifespan
  (`app/app.py`), or upstream client (`app/pesu.py`). Pick exactly one.

## 2. Registry: `app/metrics/collector.py`

```python
FOO_TOTAL = MetricFamily(
    f"{METRIC_PREFIX}foo_total",
    "One sentence: what is counted, and by what label.",
    "counter",
    ("outcome",),
)
```

Add it to `FAMILIES` next to related families (that tuple is the render order and the single source
of HELP/TYPE).

## 3. Record it

`metrics.increment(FOO_TOTAL, outcome="success")` in `app/app.py` (module singleton `metrics`), or
`self._metrics.increment(...)` in `app/pesu.py`. For a histogram,
`observe(FAMILY, seconds, **labels)` with a `time.perf_counter()` duration; every histogram shares
the bounds in `LATENCY_BUCKETS`. For a gauge, `set(FAMILY, value, **labels)` to its current
value: `upstream_circuit_state{operation}` is set by `PESUAcademy._record_circuit_state`, each
breaker's `on_change` callback (bound to its operation with `functools.partial`), which looks
`self._metrics` up when it runs so a test that swaps the collector sees the gauge move. An
unlabelled gauge is seeded at 0 like any unlabelled family; a labelled one whose label values are
known up front lists its label sets in the family's `seeds` (`upstream_circuit_state` seeds one
series per operation). Labels must exactly match the declared names or the collector raises
`ValueError`. Recording inside a `finally` is how the code guarantees exactly-once on every exit
path; do the same when the path can raise or be cancelled.

## 4. JSON view: `app/models/metrics.py`

Add a field to `MetricsModel` (camelCase on the wire automatically) with `title`, `description`
and `json_schema_extra={"example": ...}`, then populate it in `from_snapshot`. For a single-label
counter use `_counts(snapshot, FOO_TOTAL.name, "outcome")`, and for a histogram
`LatencyModel.from_snapshot(snapshot, FAMILY.name, **labels)`. Cast explicitly (`int(...)`), because
the model is strict. Import the constant at the top of the file with the others.

## 5. Documentation

- `app/docs/metrics.py`: HELP, TYPE and one sample line in `_PROMETHEUS_EXAMPLE` (in `FAMILIES`
  order), and the key in `_JSON_EXAMPLE`. A histogram's sum and per-bucket counts go in `_LATENCIES`
  instead, and `_histogram(...)` and `_latency(...)` build its part of each example.
- The repository's `docs/metrics.md`: a row in the right "What each metric means" table (Traffic,
  Failures, Authentication, Upstream, Internals), the full Prometheus example and the full JSON
  example. `test_the_metrics_doc_describes_every_family` fails until the row exists. If an accounting
  rule changes, update "How collection works" there.

## 6. Tests

- The recording path: assert the exact series after the action, using a fresh collector (the
  `collector` fixture, injected into `PESUAcademy` as the `pesu` fixture does, or
  `monkeypatch.setattr("app.app.metrics", MetricsCollector())` for the app). See
  `tests/unit/test_metrics_instrumentation.py` and `tests/unit/test_metrics_endpoints.py`.
- Update the key set in `tests/unit/test_metrics_endpoints.py::test_json_format_shape`.
- Prometheus rendering of the new family appears (`tests/unit/test_metrics_prometheus.py` style).
- `uv run pytest tests/unit/test_openapi_docs.py -q` (the Prometheus example is compared with a real
  payload).
- `uv run python scripts/export_openapi.py`, and commit `openapi.json`: the model and both examples
  are in the schema.

## 7. Verify by hand

Run the app (`run-locally`), exercise the path, then:

```bash
curl -s localhost:5000/metrics | grep foo_total
curl -s "localhost:5000/metrics?fmt=json" | python -m json.tool | grep -A3 foo
```

Check the invariants in `.agents/pesudev-skills/auth/docs/metrics.md` still hold on the numbers you see. Renaming or removing a
metric breaks anything that scrapes `/metrics`: call it out in the PR.
