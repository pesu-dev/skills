# Settled questions

Proposals that were measured or decided. Do not suggest them again, or build them as part of
something else, unless you bring what the last column asks for. `docs/decisions/` has the full
records; this list adds what was settled only in issues and pull requests.

| Proposal                                             | Outcome                                                                             | Where                                                    | What would reopen it                    |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------- | -------------------------------------------------------- | --------------------------------------- |
| A second relevance filter, or a higher rerank cutoff | Rejected: right and wrong threads score alike, so it drops both                     | `docs/decisions/0001-one-filtering-stage.md`             | A reranker that separates them          |
| A setting derived from corpus statistics             | Rejected: it goes stale and nothing notices                                         | `docs/decisions/0002-no-corpus-derived-configuration.md` | Nothing                                 |
| Mixing upvotes and relevance in one weighted score   | Rejected: it needs such a constant                                                  | `docs/decisions/0003-rank-by-upvotes.md`                 | Labels at scale (pesu-dev/ask-pesu#224) |
| Weighting newer threads higher                       | Rejected for every question at once; ages are shown instead                         | `docs/decisions/0004-no-global-recency-weight.md`        | Classifying the question first          |
| Leaving the post body out of the indexed text        | Measured, not adopted: it reaches no question that today's layout misses            | pesu-dev/ask-pesu#80, pesu-dev/ask-pesu#107              | A larger labelled set                   |
| Retrieving posts first, then their comment trees     | Measured, not adopted: within noise of today, and needs more production collections | `docs/decisions/0006-single-stage-retrieval.md`          | A larger labelled set                   |
| Raising `rerank.top_n` alone to reach more threads   | Does nothing: on the labelled questions, no correct thread is lost at that cut      | pesu-dev/ask-pesu#107                                    | A wider candidate pool                  |
| A rate limit per client on `/ask`                    | Rejected; each request's cost is bounded instead                                    | `docs/decisions/0007-no-rate-limiting.md`                | A maintainer                            |
| Indexing the subreddit wiki                          | Not adopted: no point id, no payload values, no refresh                             | `docs/decisions/0008-wiki-not-indexed.md`                | Someone solving all three               |
| Running a backfill on a Space                        | Closed unmerged: far too slow on a CPU, and a restart loses the run                 | pesu-dev/ask-pesu#89                                     | Nothing; use a GPU                      |
| Deploying `services/db` on merges to `dev`           | Rejected: every restart loses comments                                              | `docs/decisions/0010-db-deploys-only-to-production.md`   | A second, separate writer               |

Every labelled question that today's pipeline fails is lost at **retrieval**: the answering thread
never enters the candidate pool. An idea that only reorders or filters the pool cannot fix those.

Still open, so fair to work on: letting a request set its own `k` (pesu-dev/ask-pesu#85), a larger
labelled set and the evaluation script in the repository (pesu-dev/ask-pesu#131), and a Python test
suite (pesu-dev/ask-pesu#126). An issue labelled `question` is a proposal waiting for a maintainer:
discuss it there, and do not implement it.
