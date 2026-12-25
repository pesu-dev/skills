# Security, privacy and cost

`.github/SECURITY.md` has the scope and how to report a vulnerability. Never describe one in a
public issue, PR or commit.

## What there is to protect

| Asset                    | Risk                                                                                          |
| ------------------------ | --------------------------------------------------------------------------------------------- |
| `ask-pesu-prod`          | Every answer comes from it. A bad write stays until a backfill                                |
| The inference allowance  | `/ask` is public and has no login. An expensive request, repeated, stops production answering |
| Credentials              | `HF_TOKEN` in CI can push to the Spaces, and the Qdrant key in CI can write to `ask-pesu-dev` |
| Users' questions         | The server logs every question, and people write personal things in them                      |
| The two shared CPU cores | One heavy request delays everyone else's                                                      |

## Qdrant collections

| Collection      | Read by                       | Written by                                              |
| --------------- | ----------------------------- | ------------------------------------------------------- |
| `ask-pesu-prod` | Both api Spaces, contributors | The `askpesu-db` Space, and nothing else                |
| `ask-pesu-dev`  | CI, local work                | CI, and a contributor a codeowner gave a read-write key |

- Before starting `services/db` or `services/db/scripts/populate_db.py`, print the collection's name
  and check it: `grep '^QDRANT_COLLECTION=' .env`. Print that line only, never the whole file.
- `services/db` creates the collection if it does not exist, so a typo makes a new one.
- `ask-pesu-dev` is shared. Do not drop it, or fill it with something else, without asking.

## Rules for code

- **Bound what one request costs.** Anything that adds an LLM call, documents to rerank or prompt
  tokens multiplies by every visitor. Keep `max_length` on `query`, `limits.history_turns` and
  `limits.timeout_seconds` working, and bound any new input the same way.
- **Everything retrieved or posted is untrusted.** Reddit text and the client's `history` both reach
  the prompt. Neither may choose a URL, a file or a collection. The frontend renders answers as
  markdown: keep raw HTML off, and keep the link filter that `ReactMarkdown` applies by default.
- **Do not put exception text in a response.** It can carry a URL or a billing link. The `error`
  event does so today (pesu-dev/ask-pesu#121). Do not add another place.
- **Do not log more than today**: no answers, no history, no headers, no client addresses.
- The api's `/health` and `/quota` report state only. Do not add the names of keys, collections or
  hosts.
- Escape anything interpolated into the status page of `services/db/app/app.py`.

## Rules for workflows

A pull request runs its own version of the workflow files, before review, and a branch of this
repository can reach the secrets.

- Workflows that run on `pull_request` keep `permissions: contents: read` and use no secret.
- Pass `github.event.*` text to a script through `env:`, never inside `run:`.
- Do not add `pull_request_target`.

## Handling credentials

- `.env` is gitignored. Never commit it, print it, or attach it to a report. Read a key only by
  letting the program load it.
- Ask a maintainer for a key; never search the machine for one.
- Redact keys, cluster URLs and users' questions from logs you quote.
- A key that has been committed or pasted is compromised, even after a force-push. Tell a maintainer
  at once.
