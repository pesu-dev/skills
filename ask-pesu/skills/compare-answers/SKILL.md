---
name: compare-answers
description: Show what a change to ask-pesu's prompts, models or pipeline does to real answers - trace a question stage by stage (searched, found, kept, sent, answered), and compare the same questions before and after. Use to find which stage causes a wrong answer, and as the evidence for any retrieval, prompt or model change.
---

# Comparing answers

`trace.py`, next to this file, runs the real pipeline on a list of questions. For each, it prints
what was searched, then the threads sent, those above the cutoff but not sent, and those below the
cutoff. It reads Qdrant and calls the models, so it needs `.env` with a read-only key and `HF_TOKEN`
(`setup-environment`). To spend no credits, set `LLM_MODE=ollama`: good for comparing a change with
today, not for judging quality.

## The questions

Write them to a file outside the repository:

```json
[
  {"query": "What CGPA do I need to change branch after first year?"},
  {"query": "and for ECE?", "history": [{"query": "How are CSE placements?", "answer": "CSE placements are ..."}]},
  {"query": "What are the hostel fees?", "thinking": true}
]
```

Take five to ten: the one that fails, a follow-up, an abbreviation, a dated fact, something the
corpus does not have, something unrelated to PES, and a few that work today. Use invented questions,
not ones copied from the logs.

## Look at each stage

```bash
cd services/api
PYTHONPATH="$PWD" uv run python ../../.agents/skills/compare-answers/trace.py <questions.json>
```

| What you see                                         | Stage at fault                                             | Go to             |
| ---------------------------------------------------- | ---------------------------------------------------------- | ----------------- |
| `searched` lost the subject or an abbreviation       | Rewrite                                                    | `change-prompts`  |
| The right thread is in none of the three lists       | Retrieval: wording the search did not match                | `change-pipeline` |
| It is listed as below the cutoff                     | Reranking                                                  | `change-pipeline` |
| It is above the cutoff, but not sent                 | The cut to `top_n`                                         | `change-pipeline` |
| The right thread was sent, and the answer ignores it | The prompt, or the model                                   | `change-prompts`  |
| The right thread was sent, and is out of date        | Dates in the answer, not ranking (decision 0004)           | `change-prompts`  |
| No thread in r/PESU answers it                       | Nothing is wrong. "I don't have that information" is right | none              |

To check whether r/PESU has an answer at all, search Reddit in a browser.

## Before and after

1. On `origin/dev`, with your change stashed or in a second worktree:
   `... trace.py <questions.json> --answer > <scratch>/before.txt`.
1. With the change: the same command, into `<scratch>/after.txt`. For a prompt or setting, you can
   leave the code alone and pass `--config <edited copy>`.
1. Read both side by side, question by question: are the facts supported by the threads that were
   sent, are they dated, is the refusal right, is anything lost?

The phrasings and the answers differ on every run, with no change at all. So:

- run `before` twice, to see how much moves by itself;
- judge what a change is meant to affect, and do not count reworded sentences;
- "it found the thread this time" is not evidence. For a claim about retrieval, use
  `measure-retrieval`.

`--answer` runs retrieval a second time, inside `generate`, so its sources can differ slightly from
the list above them.

## Report

For each question: what changed in the threads sent and in the answer, and better, same or worse.
Include the ones that got worse. Say which models answered (Hugging Face or ollama), and paste the
before and after of the main ones into the PR.
