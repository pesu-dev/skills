# Known issues

Things in the auth repo that are wrong or misleading today, recorded so an agent is not confused by
them and does not copy them. Fix one only when the task is about it (or with a separate PR); remove
the entry here once it is fixed upstream.

| Issue                                                                                                                                     | Where                                     | Why it matters                                                                                                                  |
| ----------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Integration and functional tests that are not marked `secret_required` still call pesuacademy.com (with invalid credentials)              | `tests/integration/`, `tests/functional/` | The "no credentials" run still needs internet access; only `tests/unit` is offline                                              |
| One `DeprecationWarning` from Starlette's test client about `anyio.abc.BlockingPortal`                                                    | third party                               | Harmless; not ours to fix                                                                                                       |
| Skill and role names still say "scraper" (`update-scraper`, `scraper-specialist`), from when the service scraped PESU Academy's web pages | `.agents/pesudev-skills/auth/`            | They cover the PESU Academy API the service calls now; nothing is scraped. The names are kept so links to them do not break     |
| The README ("API Status") and the repository's `docs/metrics.md` and `docs/deployment.md` still link a Grafana metrics dashboard          | `README.md`, `docs/`                      | Grafana is retired and the dashboard answers 503; nothing keeps the counters over time. Removing the links is pesu-dev/auth#276 |
