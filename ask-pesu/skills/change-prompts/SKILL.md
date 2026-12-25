---
name: change-prompts
description: Change what ask-pesu's models are told or which models are used - the system, answer, rewrite, multi-query and title prompts, repo_id, provider, temperature, max_new_tokens and history turns - and compare real answers before and after. Use for tone, format, follow-up handling, refusals, cut-off answers or a model swap.
---

# Changing prompts and models

## Which prompt

| Prompt               | Where                                        | Model   | Decides                                       |
| -------------------- | -------------------------------------------- | ------- | --------------------------------------------- |
| `system_prompt`      | `services/api/conf/config.yaml`              | Either  | How answers are written, dated and refused    |
| `answer_prompt`      | `services/api/conf/config.yaml`              | Either  | How the question and the context are laid out |
| `rewrite_prompt`     | `services/api/conf/config.yaml`              | Primary | What a follow-up is searched as               |
| `multi_query_prompt` | `services/api/conf/config.yaml`              | Primary | The extra phrasings that are searched         |
| The title prompt     | `shorten_query` in `services/api/app/rag.py` | Primary | The conversation's name in the sidebar        |

`rewrite_prompt` and `multi_query_prompt` change **retrieval**. For those, compare the threads
found, not only the answers.

## Rules

- **Placeholders** are filled by code: `{question}` and `{context}`, `{input}` and `{chat_history}`,
  `{count}` and `{question}`. Do not rename one, and double any other literal brace.
- **The phrasings are split on newlines.** Any preamble, numbering or bullet the model adds becomes
  a search. Keep the instruction that forbids them.
- **Abbreviations stay in the query.** The index matches `CSE` and `PESSAT` literally, so both
  retrieval prompts keep the original next to its expansion.
- **`system_prompt` describes the heading `_heading` writes.** Change them together.
- **Keep the three rules that protect answers:** facts only from the context, never from earlier
  turns, and "I'm sorry, I don't have that information." when the context has nothing. The history
  carries the model's own old answers, so the second one matters.
- Do not ask for a source list: the `sources` event has them exactly.
- No list of facts about PES University that will go out of date, and no example answer with a real
  figure in it. A 4B model copies examples.
- Say one thing once. A small model follows a short list of rules better than a long one, so look
  for a rule to reword before you add another.

## Models and budgets

- `provider` must serve `repo_id` for chat with streaming. Check on the model's page, then try it.
- The thinking model must wrap its reasoning in `<think>` tags, and its `max_new_tokens` covers the
  reasoning and the answer together. When it runs out there is no answer at all.
- Changing `llm.primary` changes the rewrite, the phrasings and the titles too.
- A model change also touches the tags in `.env.example` and `docs/development.md`, the table in
  `docs/configuration.md`, and `models:` in `services/api/README.md`.
- A model that costs more is a maintainer's decision: every visitor spends the same allowance.

## Steps

1. Collect questions: the one that fails, a follow-up, one with an abbreviation, one that is dated
   (fees, cutoffs), one with no answer in the corpus, one unrelated to PES, and two that work today.
1. Record today's answers (`compare-answers`).
1. Change one prompt. Restart: the file is read at startup.
1. Compare on every question. A better answer to the first that breaks the refusals is not an
   improvement.
1. Check both modes if you changed `system_prompt` or `answer_prompt`.
1. Put the before and after in the PR, and tick "Retrieval or answer quality".
