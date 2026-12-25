---
name: triage-issue
description: Turn a PESU OAuth2 GitHub issue or a loosely worded request into a confirmed, classified problem with acceptance criteria and the next skill, checking first that its premise still holds on main and that it is not already settled. Use at the start of work that begins from an issue, a bug report, an idea or a complaint from an app developer.
---

# Triaging work for PESU OAuth2

To write or rewrite an issue, load `open-issue` instead.

## 1. Read the source

```bash
gh issue view <n> --repo pesu-dev/oauth2 --comments
gh issue list --repo pesu-dev/oauth2 --search "<keywords>" --state all
gh pr list --repo pesu-dev/oauth2 --search "<keywords>" --state all
```

Is somebody on it already, or is there an open pull request? Say so and stop: the human decides.

Is it a vulnerability that somebody reported in public? Stop, and tell the human at once. Do not
add detail to the issue.

## 2. Check the premise on `main`

- Open the code it is about on `origin/main`, and reproduce what it describes (`run-locally`).
- Check `git log -S '<name>' origin/main` for a later change that settled it.
- Check the spec for the area, and `.agents/pesudev-skills/oauth2/docs/settled-questions.md`.
- An app that cannot sign in is often misconfigured: `connect-app` has the errors and their causes.

If the premise is false, the work is done, or the idea was rejected: **stop**. Report what the issue
says, what `main` does and how you checked. Do not turn the issue into something else to do.

## 3. Classify

| Type                                    | Signals                                            | Next skill                                          |
| --------------------------------------- | -------------------------------------------------- | --------------------------------------------------- |
| Bug                                     | A wrong status, a crash, a page that does not work | `fix-bug`                                           |
| Sign-in, tokens, device flow, discovery | "my library says ...", an RFC                      | `change-oidc-flow`                                  |
| A scope, a claim, consent wording       | "the app needs ...", "what does this mean"         | `change-scopes`                                     |
| Stored credentials, sessions            | "it asks for my password again"                    | `change-vault`                                      |
| Data from PESU Academy                  | A missing or wrong field, a new resource           | `add-resource-endpoint`                             |
| PESU Academy itself                     | Sign-in fails for everybody, a new error from it   | `diagnose-production`, then `change-academy-client` |
| Portal, admin, settings                 | "a developer should be able to ..."                | `add-endpoint`, `change-ui`                         |
| A page or its look                      |                                                    | `change-ui`                                         |
| A field, an index, old documents        |                                                    | `change-data-model`                                 |
| A setting                               |                                                    | `add-configuration`                                 |
| Packages, Node, images                  |                                                    | `update-dependencies`                               |
| A failing check                         |                                                    | `fix-ci`                                            |
| A workflow, a new check                 | "CI should ..."                                    | `change-workflow`                                   |
| One app, or how to use the server       | "my app gets ...", "how do I ..."                  | `connect-app`                                       |
| A secret that leaked or is due          |                                                    | `rotate-secret`                                     |
| Docs                                    |                                                    | `update-docs`                                       |
| A new flow, scope family or role        | Nothing in the specs covers it                     | `write-spec`, before any code                       |

Say whether it **breaks** apps, and whether it changes stored data.

## 4. Acceptance criteria

Each one is a statement that a test can fail:

```markdown
- [ ] Given a testing app and a student who is not a tester, when they open the consent link, then
  they see the testing message, and never a code (integration)
```

Include the refusals, and what has to stay as it is.

## Output

The problem, whether the premise holds and how you checked, type, breaking or not, acceptance
criteria, and the next skill. Or, for a false, finished or settled one, the evidence and a draft
comment for the human to post.
