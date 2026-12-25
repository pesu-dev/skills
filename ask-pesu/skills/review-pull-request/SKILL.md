---
name: review-pull-request
description: Review or re-review someone else's ask-pesu pull request for a maintainer - fetch it without exposing credentials to its code, review it with review-change, post findings as suggestions the contributor can apply, check new commits against open threads, and report what stands between it and a merge. Posts only when the maintainer asks; never approves, merges or dismisses reviews.
---

# Reviewing a contributor's pull request

`review-change` is the checklist for the diff. This skill is what surrounds it on GitHub, in a
maintainer's session. Contributors are often students on their first PR: say what to change and why,
and make it easy to apply.

| Action                                                                                    | When                                                              |
| ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| Read the PR, its threads, checks and code                                                 | Always                                                            |
| Post a review, reply, resolve or reopen a thread                                          | Only when the maintainer asks in this session. Otherwise draft it |
| Approve, merge, dismiss a review, approve a workflow run, push to the branch, edit the PR | Never. Say what to click, and draft any message                   |

An agent working autonomously does not use this skill.

## 1. Fetch it without trusting it

```bash
gh pr view <n> --repo pesu-dev/ask-pesu --json title,author,headRefOid,mergeStateStatus,reviewDecision,body
git fetch origin dev "+refs/pull/<n>/head:refs/pr/<n>"
git diff origin/dev...refs/pr/<n>
```

Reading is safe. **Running it runs a stranger's code with your permissions**, and `load_dotenv()`
searches every folder above the module, so a worktree below a folder that has a `.env` hands it your
keys.

- Read the diff first, above all `.github/`, `scripts/`, `.pre-commit-config.yaml`,
  `pyproject.toml`, `package.json`, the Dockerfiles and notebooks.
- Let CI run its checks: those jobs have a read-only token and no secrets.
- To run it yourself, use a container that sees only a copy, with `ENV=test`:

```bash
git worktree add --detach <folder with no .env above it>/ask-pesu-pr-<n> refs/pr/<n>
cd <that folder>/ask-pesu-pr-<n>/services/api
mkdir -p conf && cp ../../conf/collection.yaml conf/ && cp ../../requirements.txt .
docker build . --tag ask-pesu-pr-<n> && docker run --rm -p 7860:7860 -e ENV=test ask-pesu-pr-<n>
```

- Prompt and pipeline changes need real answers. Once you have read the whole diff and found it
  harmless, copy only the changed `services/api/conf/config.yaml` or `services/api/app/rag.py` into
  your own checkout for `compare-answers`, with a read-only key. Put your files back afterwards.
- Remove the worktree and the ref at the end: `git worktree remove <path>`,
  `git update-ref -d refs/pr/<n>`.

## 2. Read the conversation

```bash
gh api graphql -F n=<n> -f query='query($n:Int!){repository(owner:"pesu-dev",name:"ask-pesu"){pullRequest(number:$n){
  reviewThreads(first:100){nodes{id isResolved isOutdated path line comments(first:50){nodes{databaseId author{login} body}}}}
  reviews(last:20){nodes{author{login} state submittedAt commit{oid} body}}}}}'
```

An open thread stays open until the code shows otherwise. If another reviewer has made a point,
agree in their thread instead of repeating it.

## 3. Review

Load `review-change`, and `security-review` if it applies. Then the pull request itself:

- The title becomes the commit on `dev` (with a single commit, that commit's title does): is it an
  accurate Conventional Commit?
- Does it close its issue, and stay within it?
- Are the ticked boxes true, and is the evidence there? For a prompt or retrieval change, answers
  before and after. For `services/db`, the note that it first runs in production.
- What must a maintainer do before the merge: a variable on a Space, a backfill?

## 4. Post, when asked

- **Give each fix as a suggestion the contributor can apply.** It replaces lines `start_line` to
  `line` of the PR's version, and only works inside the diff's hunks. Elsewhere, use a code block.

  ````markdown
  Why it should change, in a sentence or two, with a link to the rule.

  ```suggestion
  the replacement lines, exactly
  ```
  ````

- Apply each suggestion to a copy first, and run ruff on it.

- Post one review per round, with a short summary: what you checked, and what is left.

- For comment style, link the rule in `.github/CONTRIBUTING.md` once, and suggest the plain
  sentence.

```bash
gh api repos/pesu-dev/ask-pesu/pulls/<n>/reviews --input <review.json>
#   {"commit_id": "<head sha>", "event": "COMMENT" or "REQUEST_CHANGES", "body": "...",
#    "comments": [{"path": "services/api/app/rag.py", "start_line": 88, "line": 90, "side": "RIGHT", "body": "..."}]}
gh api repos/pesu-dev/ask-pesu/pulls/<n>/comments/<comment id>/replies -f body='...'
gh api graphql -f query='mutation{resolveReviewThread(input:{threadId:"<id>"}){thread{isResolved}}}'
```

## 5. Look again after new commits

Fetch again, and compare with the last commit you reviewed: `git diff <old sha> refs/pr/<n>`, or,
after a rebase, the two diffs against `origin/dev`. Resolve a thread only when everything in it is
done. New code gets a full review.

## 6. Ready to merge?

- The checks pass, and an approving review from a code owner came after the last push
  (`.github/CODEOWNERS`).
- No open thread, and no standing "changes requested".
- Variables are set on the Spaces first: a merge to `dev` deploys `askpesu-dev` at once.
- It is squash-merged. Check the title that GitHub proposes.
- If it makes the agent material stale, `update-agent-skills` comes next.

## Report

```markdown
## Verdict
ready to merge | changes required | waiting on the maintainer (<what>)
## Outstanding (most severe first)
1. `<file>:<line>`: <problem>. Thread: <link or "new">.
## Done since the last round
## Before merging (maintainer)
```

Never report a check as passing that you did not see pass.
