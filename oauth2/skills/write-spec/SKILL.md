---
name: write-spec
description: Write or amend a PESU OAuth2 design in docs/superpowers/specs - goal, decisions with their reasons, flow, errors, data model, threats, open items - so a maintainer can agree before anything is built. Use for a new flow, scope family, collection, role or trust boundary, and when a change contradicts an approved spec.
---

# Writing a design

The specs in `docs/superpowers/specs/` are the contract: code is reviewed against them. Agreeing on
two pages is cheaper than sending back a large pull request, which has happened here.

| Needs a spec                                                                           | Does not                            |
| -------------------------------------------------------------------------------------- | ----------------------------------- |
| A new way to sign in, or a new grant                                                   | A bug fix                           |
| A new family of scopes, or a new kind of data stored or released                       | A new field in an existing resource |
| A new role, or a new right for an existing one                                         | A new page over existing routes     |
| A new collection, or a change in what a stored value means                             | A new optional field                |
| Anything a spec or `.agents/pesudev-skills/oauth2/docs/settled-questions.md` rules out | A refactor                          |

## 1. Prepare

- Read the specs it touches, the settled questions, and the standard if there is one.
- Read the code that would change. A design that ignores what exists gets built twice.
- List the choices that somebody could reasonably make differently. Those are the decisions.
- If the request leaves one open that changes the design, ask the human now, one question with a
  recommendation.

## 2. Write

Copy the shape of `docs/superpowers/specs/2026-10-23-device-flow-design.md`. Name the file
`<date>-<topic>-design.md`, with the date as `YYYY-MM-DD`.

| Section            | Says                                                                                          |
| ------------------ | --------------------------------------------------------------------------------------------- |
| Header             | Status (`Proposed`), date, which spec it extends or amends                                    |
| Goal               | Who gets what, in two sentences                                                               |
| Flow               | The steps, with real routes and parameters                                                    |
| Decisions          | A table: topic, decision, and the reason with the alternative that lost                       |
| Error contract     | Status, `error`, meaning                                                                      |
| Data model changes | Collections, fields, indexes, how long things live, and what old documents look like          |
| Threats            | Who could abuse it and what stops them: a stranger, a student, an app's owner, a stolen token |
| Ending access      | How a student, a developer and an admin each take it back                                     |
| Acceptance         | Criteria that a test can fail                                                                 |
| Out of scope       | What it leaves out on purpose                                                                 |
| Open items         | What is not known yet, and how it will be found out                                           |

Two pages are usually enough. Leave out a section that would say nothing. Describe what is known
from PESU Academy as "seen on <date>", and never as certain.

## 3. Get it agreed

Open it as a pull request of its own, with nothing else in it (`open-pull-request`), and say which
decisions you want an answer on. **Do not build it before a maintainer has agreed**, unless the
human you work for says otherwise.

## 4. Keep it true

- The pull request that builds it sets the status to `Implemented` and corrects what turned out
  differently, with the reason.
- A later change to a decision edits the spec, or adds one that says `Amends:` and links back.
- Split a large design into pull requests that each work alone, bottom first: data, route, page,
  docs.
