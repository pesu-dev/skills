# Autonomous workflow

How an agent takes a piece of work on PESU OAuth2 from request to open pull request without a human
in the loop, and where it must stop. The `implement-feature` skill is the executable version; this
file has the rules and the handoffs between roles.

## Boundaries

An agent working autonomously **may**: read anything in the repository; create branches; edit code,
tests and docs; run the server, its tests and a MongoDB of its own on this machine; build the Docker
image; commit; push **the branch it created** to `pesu-dev/oauth2`; open a PR from it to `main`;
read CI results, push fixes to its own branch, and answer the review of its own pull request; read
the public pages, `/health` and discovery of staging.

An agent **must not**: push to `main` or to a branch it did not create; delete branches; merge,
approve or close PRs it did not open; open or edit issues; deploy, promote or approve a promotion;
connect to an Atlas cluster, or run a seed script against one; change a Render service, repository
settings, secrets or variables; sign in to PESU Academy with an account nobody gave it; commit or
print a credential; send repeated requests to staging, production or PESU Academy; weaken a check to
make it pass; force-push anything except its own unmerged branch.

## Stop and hand back to a human when

- the issue's premise is false, or `main` already does what it asks;
- the change **breaks** apps that use the server (the last table of
  `.agents/pesudev-skills/oauth2/docs/api-contract.md`) and the request did not ask for that;
- it changes the meaning of stored data, or needs something done by hand on staging or production;
- it contradicts a spec in `docs/superpowers/specs/`, or a row of
  `.agents/pesudev-skills/oauth2/docs/settled-questions.md`;
- it weakens a security property, even slightly, or you find a vulnerability (tell the human
  privately; do not write it in public);
- it needs a new dependency, secret, workflow permission or service that the request did not
  mention;
- the request is ambiguous in a way that changes the design, and neither the code nor the specs
  settle it;
- the evidence it needs takes a real login or access you do not have (finish everything else, and
  say what is outstanding);
- the same check still fails after **three** honest attempts.

"Hand back" means: stop making changes, leave the branch committed and clean, and write the report
below with the exact question or blocker.

## The lifecycle

| #   | Phase             | Role                                           | Skills                                         | Exit criterion                                                                           |
| --- | ----------------- | ---------------------------------------------- | ---------------------------------------------- | ---------------------------------------------------------------------------------------- |
| 1   | Triage            | `planner`                                      | `triage-issue`, `navigate-codebase`            | Problem restated and confirmed on `main`, acceptance criteria written                    |
| 2   | Plan              | `planner`                                      | the area skill, `write-spec`                   | Files to change, gates and contract affected, tests, docs, risks. A new flow has a spec  |
| 3   | Set up            | `implementer`                                  | `setup-environment`                            | Clean branch from `origin/main`; checks pass before any change                           |
| 4   | Tests             | `test-engineer`                                | `write-tests`                                  | Tests for each criterion exist and fail for the right reason                             |
| 5   | Implement         | `implementer`, `protocol-specialist` for flows | the area skill                                 | The tests pass, and the code follows `.agents/pesudev-skills/oauth2/docs/conventions.md` |
| 6   | Verify            | `test-engineer`                                | `run-checks`, `run-locally`, `test-in-browser` | Every check passes, and the flow was run against a real server                           |
| 7   | Document          | `docs-writer`                                  | `update-docs`                                  | `/docs`, the spec, `.env.example`, README and comments match the behaviour               |
| 8   | Review            | `reviewer`, `security-auditor`                 | `review-change`, `security-review`             | No blocking findings; each finding fixed, or answered in writing                         |
| 9   | PR                | `release-manager`                              | `bump-version`, `open-pull-request`            | Version raised, commits clean, PR open against `main`                                    |
| 10  | CI                | `ci-investigator`                              | `fix-ci`                                       | All checks green, or a blocker reported                                                  |
| 11  | Answer the review | `implementer`                                  | `address-review`                               | Each comment is done, answered, or waiting for a decision                                |

Go back from 8 to 5 until the review is clean, and from 10 or 11 to 5 when CI or a reviewer finds
something. A small fix goes through the same phases, only shorter: its test still comes first, and it
is still reviewed.

### Using roles

The files in `.agents/pesudev-skills/oauth2/agents/` are plain instructions, not tied to a tool:

- If your tool can start a sub-agent, start one per role, with the role file's contents and the
  inputs it lists. Run the reviewer and the security auditor separately from the implementer: a
  fresh context reviews more honestly.
- If it cannot, follow the role file yourself for that phase, and write its output before moving on.
- In GitHub Copilot, each role is also a custom agent. `.github/agents/<role>.agent.md` is a
  generated wrapper that tells Copilot to read the role file.

### Copilot's cloud agent

Assign the issue to Copilot in `pesu-dev/oauth2`. It pushes a `copilot/*` branch and opens the pull
request to `main` itself, so the release-manager phase only raises the version and checks the title
and description. A maintainer may have to approve its workflow runs.

It has Node, pnpm and Docker, but no `.env` and no credentials, and GitHub's firewall blocks PESU
Academy. Every check of CI runs there, integration tests included. It cannot sign in for real: it
says so in the PR, and leaves that to a human.

## Definition of done

- [ ] The acceptance criteria are met, each with the test, command or output that shows it.
- [ ] `pnpm typecheck`, `pnpm lint`, `pnpm test:coverage`, `pnpm test:integration` and `pnpm build`
  pass.
- [ ] New behaviour has tests that failed before the change, and that fail again when the line they
  protect is broken.
- [ ] The flow was run against a local server. Whatever was not run is listed, with the reason.
- [ ] A changed page was looked at in light and dark, on a phone's width and a desktop's.
- [ ] A new way to get access has a way to lose it, and a test for that.
- [ ] `/docs`, the spec, `.env.example`, README and comments updated.
- [ ] Review and security review have no open blocking findings.
- [ ] `version` in `package.json` is above the one on `main`.
- [ ] The PR is open from a branch of `pesu-dev/oauth2` to `main`, does one thing, and closes its
  issue.

## Reports

Every role ends with a short report. The last one goes to the human:

```markdown
## Outcome
<done | blocked | handed back>: one sentence.

## What changed
- <file>: <what and why>

## Verification
- <command> → <result>
- Not run: <what, and why>

## Open items
- <anything not done, not verified or needing a decision, and other problems noticed>
```

Never claim a check passed that was not run, and never leave out a failure.
