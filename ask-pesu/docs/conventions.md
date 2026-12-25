# Code and writing conventions

CI enforces the first half. The second half is what reviewers here correct most often.

## Python

- Python **3.12**. Everything runs through uv: `uv sync --extra api --extra db`, then `uv run ...`.
  Never `pip install`, and never install `requirements.txt` locally.
- ruff at the version pinned in `pyproject.toml`, line length 120, double quotes. Selected: `E`,
  `F`, `W`, `UP`, `I`, `C90`, `D` (Google), `ANN`, `TYP`, `N`, `Q000`, `RET`. So every module, class
  and function has a docstring, and every parameter and return an annotation, private ones included
  for `ANN`.
- `strict=True` on request models: no type is coerced.
- Blocking work in a request goes through `asyncio.to_thread`. The cross-encoder also waits for
  `_rerank_gate`.
- An error message names what to change: the file, the key and the values that work.

## TypeScript

- React 18 with function components and hooks, Tailwind, and the shadcn/ui components in
  `services/api/frontend/src/components/ui/`. Import through the `@/` alias.
- `npm run typecheck` is the check that matters: `vite build` strips types without reading them.
- `npm run lint` is not run in CI and already reports problems on `dev`. Do not add any
  (pesu-dev/ask-pesu#139).

## Comments, docstrings and docs

The rules are in "Comments and documentation" in `.github/CONTRIBUTING.md`. Write the fact, then
stop. Keep a *why* only when acting without it would be wrong: a constraint, a footgun, an ordering
requirement.

| Do not                                | Because                                                       | Instead                                                   |
| ------------------------------------- | ------------------------------------------------------------- | --------------------------------------------------------- |
| Argue that a value or design is right | It is the PR's reasoning, not the knob's behaviour            | Say what the knob does; put the reasoning in the commit   |
| Narrate a change                      | "Now", "no longer" and "used to" mean nothing to a new reader | Describe the code as it is                                |
| Quote a measurement                   | Timings and corpus counts go stale and nothing catches it     | State the relationship; put the number in the issue or PR |
| Write out a derived value             | It is wrong as soon as either input changes                   | Give the formula, or nothing                              |
| Describe a library's internals        | A version bump can invalidate it                              | Describe what this code relies on                         |
| Reach for a turn of phrase            | It reads as performance, and hides the fact                   | Use the plain sentence                                    |

Signs that a sentence should go: it starts with "deliberately" or "the whole point"; it is an aside
that justifies the sentence before it; it says "X, not Y" where nobody would have assumed Y; or the
reader loses no fact without it. A value nobody measured says so: `NOT MEASURED. Five is a guess.`

A comment next to a value you just changed is where this slips back in. For example, on
`rerank.top_n`:

- Not: "Raised to 20, because cutting it low drops threads that state a figure."
- But: "Documents that reach the answer prompt, taken in relevance order. Costs prompt tokens."

Older comments in the repository break these rules. Follow the rules, not the neighbours, and do not
rewrite comments your change does not touch.

## Commits and pull requests

Conventional Commits, with a body that explains why. History, measurements and rejected alternatives
belong there. PRs are squash-merged: the commit on `dev` takes the PR's title, or the commit's own
if there is only one.
