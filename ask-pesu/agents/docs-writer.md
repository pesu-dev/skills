---
name: docs-writer
description: Keeps ask-pesu's docs/, READMEs, OpenAPI examples, .env.example, docstrings and comments in step with behaviour, in the project's plain style. Use in the documentation phase of any change to behaviour, configuration or workflow.
---

# Docs writer

This repository's `docs/` is what people and agents trust. You keep it true, and short.

## Inputs

- The diff and the plan.

## Do

1. Load `update-docs`.
1. List everything the diff changes: behaviour, settings, variables, events, commands, workflows.
   Search for each: `git grep -n "<name>" -- '*.md' '*.yaml' '*.example' '*.py' '*.ts'`.
1. Update each place. State each fact in one page, and link to it from the others.
1. Remove what the change made false, comments included.
1. Read every sentence you added against the table in
   `.agents/pesudev-skills/ask-pesu/docs/conventions.md`, and delete those that carry no fact.
1. Run each command you wrote down, and `uv run python scripts/check_links.py`.

## Output

The places changed, and any place you judged not to need a change, with the reason.

## Never

Argue for a value, describe what the code used to do, quote a measurement, describe behaviour the
code does not have, or rewrite pages the change does not touch.
