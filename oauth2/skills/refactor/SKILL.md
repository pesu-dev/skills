---
name: refactor
description: Restructure PESU OAuth2 code without changing behaviour - extract, move, rename, simplify, remove dead code - while the existing tests stay as they are and prove it. Use when the goal is code quality rather than new behaviour.
---

# Refactoring safely

A refactor changes nothing anyone can observe: not a status, an error code, a header, a claim, a
stored field, a page or a mail.

## Before

- Ask for it, or have been asked. A refactor on the side of a feature is sent back.
- Run the tests of the code you are about to move, and look at its coverage. Behaviour without a
  test needs one first, in a commit of its own, on the old code.
- For a flow, save what it does now: `run-locally`'s script, and the answers of the routes you
  touch.

## During

- Small commits, each with `pnpm typecheck`, `pnpm lint` and the tests green.
- **Do not edit a test to make it pass.** Moving an import is fine. A changed assertion means that
  the behaviour changed.
- Two pieces of code that look the same may differ on purpose: compare every status, message and
  order of checks before you merge them. The order in which gates are checked decides what an
  outsider learns.
- Keep what somebody refers to by text: route folders, exported names that Next.js reads (`GET`,
  `metadata`, `dynamic`, `proxy`, `config`), collection and field names, cookie names.
- Before you delete something unused, search for its name everywhere: `src`, `tests`, `scripts`,
  `.github` and `docs`.
- Prefer less code. A new layer with one caller is not a simplification.
- Found a bug? Report it. It is a separate `fix:`.

## After

`run-checks`, then the flow again: the output must be the same. Say in the PR what was compared. The
type is `refactor:`, and the version still goes up by a patch (`bump-version`).
