---
name: review-pull-request
description: Review or re-review someone else's PESU OAuth2 pull request for a maintainer - fetch it without exposing credentials to its code, review it with review-change, post findings as suggestions the contributor can apply, check new commits against open threads, and report what stands between it and a merge. Posts only when the maintainer asks; never approves, merges or dismisses reviews.
---

# Reviewing a contributor's pull request

`review-change` is the checklist for the diff. This skill is what surrounds it on GitHub, in a
maintainer's session. Contributors are often students: say what to change and why, and make it easy
to apply.

| Action                                                                                    | When                                                              |
| ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| Read the PR, its threads, checks and code                                                 | Always                                                            |
| Post a review, reply, resolve or reopen a thread                                          | Only when the maintainer asks in this session. Otherwise draft it |
| Approve, merge, dismiss a review, approve a workflow run, push to the branch, edit the PR | Never. Say what to click, and draft any message                   |

An agent working autonomously does not use this skill.

**A vulnerability that is already on `main` does not belong in a review**, which is public. Tell the
maintainer. One that only this PR would add can be pointed out there.

## 1. Fetch it without trusting it

```bash
gh pr view <n> --repo pesu-dev/oauth2 --json title,author,headRefOid,mergeStateStatus,reviewDecision,body
git fetch origin main "+refs/pull/<n>/head:refs/pr/<n>"
git diff origin/main...refs/pr/<n>
```

Reading is safe. **Running it runs a stranger's code with your permissions**: `pnpm install`, a test
and even `eslint` execute files of the branch, and your checkout has an `.env`.

- Read the diff first, above all `.github/`, `.githooks/`, `scripts/`, `package.json`,
  `pnpm-lock.yaml`, `pnpm-workspace.yaml`, every `*.config.*` file and the `Dockerfile`.
- Let CI run its checks: those jobs have no secrets.
- To run it yourself, use a separate worktree and a container that sees only that, without the
  Docker socket:

```bash
git worktree add --detach ../oauth2-pr-<n> refs/pr/<n>
cd ../oauth2-pr-<n>
docker build --target deps -t oauth2-pr-<n> .
docker run --rm -it -p 127.0.0.1:3000:3000 -v "$PWD":/app -v /app/node_modules oauth2-pr-<n> sh
```

- Give it a database of its own and secrets made for it, never your `.env`.
- Remove the worktree and the ref at the end: `git worktree remove <path>`,
  `git update-ref -d refs/pr/<n>`.

## 2. Read the conversation

```bash
gh api graphql -F n=<n> -f query='query($n:Int!){repository(owner:"pesu-dev",name:"oauth2"){pullRequest(number:$n){
  reviewThreads(first:100){nodes{id isResolved isOutdated path line comments(first:50){nodes{databaseId author{login} body}}}}
  reviews(last:20){nodes{author{login} state submittedAt commit{oid} body}}}}}'
```

An open thread stays open until the code shows otherwise. If another reviewer has made a point,
agree in their thread instead of repeating it.

## 3. Review

Load `review-change` and `security-review`. Then the pull request itself:

- The title becomes the commit on `main` (with a single commit, that commit's title does): is it an
  accurate Conventional Commit?
- Is it one piece of functionality, and does it close its issue?
- Is the version raised, by the right step (`bump-version`)?
- Are the ticked boxes true? Do screenshots show invented data?
- What must a maintainer do before the merge: a variable on Render, an index, a check of the data?

## 4. Post, when asked

- **Give each fix as a suggestion the contributor can apply.** It replaces lines `start_line` to
  `line` of the PR's version, and only works inside the diff's hunks. Elsewhere, use a code block.

  ````markdown
  Why it should change, in a sentence or two.

  ```suggestion
  the replacement lines, exactly
  ```
  ````

- Apply each suggestion to a copy first, and run the type check and the tests on it.

- Post one review per round, with a short summary: what you checked, and what is left. Mark what is
  only a preference as a nit.

```bash
gh api repos/pesu-dev/oauth2/pulls/<n>/reviews --input <review.json>
#   {"commit_id": "<head sha>", "event": "COMMENT" or "REQUEST_CHANGES", "body": "...",
#    "comments": [{"path": "src/lib/oidc/jwt.ts", "start_line": 88, "line": 90, "side": "RIGHT", "body": "..."}]}
gh api repos/pesu-dev/oauth2/pulls/<n>/comments/<comment id>/replies -f body='...'
gh api graphql -f query='mutation{resolveReviewThread(input:{threadId:"<id>"}){thread{isResolved}}}'
```

## 5. Look again after new commits

Fetch again, and compare with the last commit you reviewed: `git diff <old sha> refs/pr/<n>`, or,
after a rebase, the two diffs against `origin/main`. Resolve a thread only when everything in it is
done. New code gets a full review.

## 6. Ready to merge?

- `Greenlight - CI checks` passes, and a code owner approved after the last push
  (`.github/CODEOWNERS`).
- No open thread: the ruleset requires each one to be resolved.
- Variables are set on the staging service first, because the merge deploys it.
- It is squash-merged through the merge queue. Check the title that GitHub proposes.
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
