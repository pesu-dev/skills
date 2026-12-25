---
name: security-review
description: Security, privacy and cost review of an ask-pesu change - credentials, users' questions, request cost on a public endpoint, untrusted Reddit text and history, rendering, the right Qdrant collection, workflow secrets and dependencies. Use for changes to request handling, prompts, logging, the frontend's rendering, workflows or dependencies.
---

# Security review

What is protected, and the rules: `.agents/pesudev-skills/ask-pesu/docs/security.md`.

## 1. Follow the data

For each changed line that reads a request, retrieved text, model output or an exception, or that
writes a log, a response, a prompt, the page or a file: what can flow through it?

## 2. Ask

| Question                                                 | How to check                                                                                                |
| -------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Can a key reach a log, a response or the page?           | Exceptions from Qdrant and Hugging Face carry URLs and headers. Look at every new `str(error)` and f-string |
| Does it log more about users?                            | Compare new `logging` calls with today's. No answers, history or addresses                                  |
| What does the most expensive request cost now?           | LLM calls × tokens, documents reranked, seconds held. Compare with `dev`                                    |
| Is every new input bounded?                              | `max_length`, a list limit, strict types. Nested fields too                                                 |
| Can one visitor slow down the others?                    | Work on the event loop, a lock held across an await, a raised `rerank.concurrency`                          |
| Can a refused provider still be called?                  | Each LLM call checks the cooldown, and records a refusal                                                    |
| Can Reddit text or `history` steer more than the answer? | Neither may pick a tool, URL, file, collection or filter                                                    |
| Can an answer run code on the page?                      | No raw HTML, no `dangerouslySetInnerHTML`, no `javascript:` links                                           |
| Can it write to the wrong collection?                    | No default for `QDRANT_COLLECTION`, no new writer, no delete or recreate                                    |
| Who can run this workflow code, with which secrets?      | `on:`, `permissions:`, and `${{ github.event.* }}` inside `run:`                                            |
| Is anything secret or personal in the diff?              | Search below. Notebook outputs, screenshots and PR text too                                                 |

```bash
git diff origin/dev...HEAD | grep -nE "^\+.*(logging\.|print\(|str\((e|error|exc)\))"
git diff origin/dev...HEAD | grep -niE "^\+.*(hf_[a-z0-9]{10}|api[_-]?key|secret|token|eyJ[a-z0-9]{10}|\.cloud\.qdrant\.io)"
git diff origin/dev...HEAD -- .github | grep -nE "^\+.*(secrets\.|permissions|pull_request_target|github\.event)"
```

Read every hit: most are harmless names.

## 3. Prove it

Send the request to a local api, or call the function with the hostile input. For cost, count the
calls. Never test on a live Space.

## 4. Dependencies

```bash
uvx pip-audit --disable-pip --no-deps -r <(grep -v '+cpu' requirements.txt)   # torch's +cpu build is not on PyPI
(cd services/api/frontend && npm audit --omit=dev)
```

Report what the change adds. Findings that `dev` has too are listed separately. For a new package:
who maintains it, its licence, and what it runs at install.

## 5. Report

Severity (`critical|high|medium|low`), what leaks or what can be abused, the scenario and the fix.
An exploitable problem, new or old, goes **only** to the human, with a pointer to
`.github/SECURITY.md`.
