# Autonomous workflow

How an agent takes a piece of work on ask-pesu from request to open pull request without a human in
the loop, and where it must stop. The `implement-feature` skill is the executable version; this file
has the rules and the handoffs between roles.

## Boundaries

An agent working autonomously **may**: read anything in the repository; create branches; edit code
and docs; run the api, the frontend and the checks; read `ask-pesu-prod` with a read-only key; ask
the pipeline a handful of questions; build Docker images; commit; push **the branch it created** to
`pesu-dev/ask-pesu`; open a PR from it to `dev`; read CI results, push fixes to its own branch, and
answer the review of its own pull request.

An agent **must not**: write to any Qdrant collection, which includes starting `services/db` or
running `services/db/scripts/populate_db.py` without `--dry-run`; push to `dev` or `main`, or to a
branch it did not create; delete branches; merge, approve or close PRs it did not open; open or edit
issues; start a deploy, or push to, restart or reconfigure a Space; change repository settings,
secrets or variables; commit or print a credential; send repeated requests to a live Space; weaken a
check to make it pass; force-push anything except its own unmerged branch.

## Stop and hand back to a human when

- the issue's premise is false, or `dev` already does what it asks;
- the change **breaks** a consumer (a stream event, a request or response field, a stored
  conversation) and the request did not ask for that;
- it changes a value in `conf/collection.yaml`, the document text, or anything else that needs a
  re-index;
- it contradicts a record in `docs/decisions/` or a row of
  `.agents/pesudev-skills/ask-pesu/docs/settled-questions.md`, or the issue is labelled `question`;
- it needs a new secret, service, workflow permission, collection or dependency that the request did
  not mention;
- the request is ambiguous in a way that changes the design, and the code does not settle it;
- the evidence the change needs takes a key you do not have (finish everything else, and say what is
  outstanding);
- the same check still fails after **three** honest attempts, or inference credits have run out.

"Hand back" means: stop making changes, leave the branch committed and clean, and write the report
below with the exact question or blocker.

## The lifecycle

| #   | Phase             | Role                                             | Skills                              | Exit criterion                                                                                |
| --- | ----------------- | ------------------------------------------------ | ----------------------------------- | --------------------------------------------------------------------------------------------- |
| 1   | Triage            | `planner`                                        | `triage-issue`, `navigate-codebase` | Problem restated and confirmed on `dev`, acceptance criteria written                          |
| 2   | Plan              | `planner`                                        | the area skill                      | Files to change, both sides of every pair, docs, the evidence to collect, risks               |
| 3   | Set up            | `implementer`                                    | `setup-environment`                 | Clean branch from `origin/dev`; checks pass before any change                                 |
| 4   | Baseline          | `test-engineer`                                  | `run-locally`, `compare-answers`    | The behaviour today is recorded: a reproduction, a response, or answers                       |
| 5   | Implement         | `implementer`, `rag-specialist` for the pipeline | the area skill                      | The code meets the criteria and follows `.agents/pesudev-skills/ask-pesu/docs/conventions.md` |
| 6   | Verify            | `test-engineer`                                  | `run-checks`, `run-locally`         | Every check passes, and the changed path was run, not only read                               |
| 7   | Document          | `docs-writer`                                    | `update-docs`                       | `docs/`, OpenAPI examples, `.env.example` and comments match the behaviour                    |
| 8   | Review            | `reviewer`, `security-auditor`                   | `review-change`, `security-review`  | No blocking findings; each finding fixed, or answered in writing                              |
| 9   | PR                | `release-manager`                                | `open-pull-request`                 | Commits clean, PR open against `dev`                                                          |
| 10  | CI                | `ci-investigator`                                | `fix-ci`                            | All checks green, or a blocker reported                                                       |
| 11  | Answer the review | `implementer`                                    | `address-review`                    | Each comment is done, answered, or waiting for a decision                                     |

Go back from 8 to 5 until the review is clean, and from 10 or 11 to 5 when CI or a reviewer finds
something. Phase 4 comes before the change because there is no test suite to compare against
afterwards.

### Using roles

The files in `.agents/pesudev-skills/ask-pesu/agents/` are plain instructions, not tied to a tool:

- If your tool can start a sub-agent, start one per role, with the role file's contents and the
  inputs it lists. Run the reviewer and the security auditor separately from the implementer: a
  fresh context reviews more honestly.
- If it cannot, follow the role file yourself for that phase, and write its output before moving on.
- In GitHub Copilot, each role is also a custom agent. `.github/agents/<role>.agent.md` is a
  generated wrapper that tells Copilot to read the role file.

### Copilot's cloud agent

Assign the issue to Copilot in `pesu-dev/ask-pesu`. It pushes a `copilot/*` branch and opens the
pull request to `dev` itself, so the release-manager phase only checks the title and description. A
maintainer may have to approve its workflow runs.

It has no `.env`, and GitHub's firewall blocks Qdrant and may block Hugging Face. It can use
`ENV=test`, call functions directly and run every CI check. It cannot run the pipeline: it says so
in the PR, and leaves before-and-after answers to a human.

## Definition of done

- [ ] The acceptance criteria are met, each with the command or output that shows it.
- [ ] `uv run pre-commit run --all-files` and `uv run python scripts/check_duplication.py` pass.
- [ ] Frontend change: `npm run typecheck`, `npm test` and `npm run build` pass, and the page was
  looked at.
- [ ] The changed path was run. Whatever was not run is listed, with the reason.
- [ ] Prompt, model, retrieval or ranking change: answers before and after are in the PR.
- [ ] Dependency or Dockerfile change: `requirements.txt` recompiled, and both images build and
  start.
- [ ] Both sides of every pair in `.agents/pesudev-skills/ask-pesu/docs/contracts.md` changed.
- [ ] `docs/`, OpenAPI examples, `.env.example` and comments updated.
- [ ] Review and security review have no open blocking findings.
- [ ] The PR is open from a branch of `pesu-dev/ask-pesu` to `dev`, closes its issue, and says so if
  it touches `services/db`.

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
