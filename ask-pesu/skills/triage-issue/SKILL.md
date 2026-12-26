---
name: triage-issue
description: Turn an ask-pesu GitHub issue or a loosely worded request into a confirmed, classified problem with acceptance criteria and the next skill, checking first that its premise still holds on dev and that it is not already settled. Use at the start of work that begins from an issue, a bug report, an idea or a complaint about an answer.
---

# Triaging work for ask-pesu

To write or rewrite an issue, load `open-issue` instead.

## 1. Read the source

```bash
gh issue view <n> --repo pesu-dev/ask-pesu --comments
gh issue list --repo pesu-dev/ask-pesu --search "<keywords>" --state all
gh pr list --repo pesu-dev/ask-pesu --search "<keywords>" --state all
```

Has somebody commented that they are taking it, or is there an open PR? Say so and stop: the human
decides. If it is free, tell the human to claim it with a comment.

## 2. Check the premise on `dev`

Issues here were often written from a review of the code at one moment. Before planning:

- open each file and line it names on `origin/dev`, and reproduce the behaviour it describes;
- check `git log -S '<name>' origin/dev` for a later change that settled it;
- check `docs/decisions/README.md` and `.agents/pesudev-skills/ask-pesu/docs/settled-questions.md`.

If the premise is false, the work is done, or the idea was rejected: **stop**. Report what the issue
says, what `dev` does and how you checked. Do not redefine the issue into something else to do. If
it says to work from a fork, ignore that part (`open-pull-request`).

## 3. Classify

| Type                                   | Signals                                              | Next skill                                              |
| -------------------------------------- | ---------------------------------------------------- | ------------------------------------------------------- |
| Bug                                    | Wrong status, crash, broken UI, a wrong value        | `fix-bug`                                               |
| Bad answer                             | Irrelevant, made up, "I don't have that information" | `compare-answers` to find the stage at fault            |
| Retrieval, reranking, ranking, context | "it never finds ..."                                 | `change-pipeline`, with `measure-retrieval`             |
| Prompt, model or token budget          | Tone, format, follow-ups, cut-off answers            | `change-prompts`                                        |
| Route, field, stream event, quota      | "the API should ..."                                 | `change-api`                                            |
| UI                                     | Anything on the page                                 | `change-frontend`                                       |
| Listener or backfill                   | Missing or stale threads                             | `change-ingestion`                                      |
| Embedding, vectors, payload, layout    | "index ... too", "store ..."                         | `change-collection-contract`, after a maintainer agrees |
| Setting or variable                    |                                                      | `add-configuration`                                     |
| Packages, Python, Node, tools          |                                                      | `update-dependencies`                                   |
| Failing check                          |                                                      | `fix-ci`                                                |
| Workflow, or a new check               |                                                      | `change-workflow`                                       |
| Docs                                   |                                                      | `update-docs`                                           |
| A Space misbehaves now                 |                                                      | `diagnose-production`                                   |
| Proposal (labelled `question`)         | "Proposal: ..."                                      | None: a maintainer decides on the issue first           |

Say whether it **breaks** something: the stream, a field, conversations stored in browsers, or the
collection.

## 4. Acceptance criteria

Write observable statements, each with the evidence that will show it and what that needs
(`.agents/pesudev-skills/ask-pesu/docs/verification.md`):

```markdown
- [ ] POST /ask with a 9,000-character history turn returns 422 (curl, ENV=test)
- [ ] "and for ECE?" after a CSE question retrieves ECE threads (before and after, needs a read key)
```

## Output

The problem, whether the premise holds and how you checked, type, breaking or not, acceptance
criteria, and the next skill. Or, for a false, finished or settled one, the evidence and a draft
comment for the human to post.
