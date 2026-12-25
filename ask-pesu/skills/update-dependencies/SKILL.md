---
name: update-dependencies
description: Add, upgrade or remove an ask-pesu dependency - Python packages through pyproject.toml, uv.lock and the compiled requirements.txt, npm packages, ruff, Python or Node versions, base images and GitHub Actions - and prove both images still build. Use for any version change or new package.
---

# Updating dependencies

A new package needs the human's agreement unless the issue asks for it. Look for the function in
what is already installed first.

## Python

| Needed by       | Goes in                                   |
| --------------- | ----------------------------------------- |
| Both services   | `[project] dependencies`                  |
| One service     | The `api` or `db` extra                   |
| Developers only | The `dev` group                           |
| torch           | The `cpu` and `gpu` groups, both together |

```bash
# edit pyproject.toml, then:
uv lock                                             # or: uv lock --upgrade-package <name>
uv sync --extra api --extra db
uv pip compile pyproject.toml --extra api --extra db --group cpu \
  --python-platform linux --python-version 3.12 -o requirements.txt
git diff --stat pyproject.toml uv.lock requirements.txt
```

- Commit all three files. CI recompiles `requirements.txt` and fails on a difference.
- **Keep `--group cpu`.** `grep '^torch' requirements.txt` must show `+cpu`, and
  `grep -c nvidia requirements.txt` must print 0.
- Existing pins stay unless you ask for an upgrade. `--upgrade` moves everything: do that only when
  it is the task.
- Import a package? Declare it, even if another brings it in.

**The embedding stack is a contract.** `sentence-transformers`, `transformers`, `torch`,
`tokenizers` and `fastembed` decide what a vector is. After upgrading one, embed the same few texts
with the old and the new version and compare. If they differ by more than rounding, new points no
longer match the stored ones. That is a `change-collection-contract` question, not an upgrade.

`langchain-qdrant` and `langchain-classic` are the other two to check by running: the pipeline
relies on `_id` in the metadata, on the retrieval mode and on how phrasings are parsed.

## ruff

`rev` in `.pre-commit-config.yaml` and `ruff==` in `pyproject.toml` move together
(`check_duplication.py`). Fix what the new version reports in a commit of its own.

## npm

```bash
cd services/api/frontend
npm install <package>@<version>                     # commit package.json and package-lock.json
npm ci && npm run typecheck && npm test && npm run build
```

Then look at the page (`change-frontend`). Major upgrades of React, Vite or Tailwind have their own
issue, pesu-dev/ask-pesu#205.

## Python and Node versions, images, actions

- **Python 3.12** is named in `.python-version`, `requires-python`, ruff's `target-version`, the
  compile command, both Dockerfiles, both service READMEs and the workflows. Find them with
  `git grep -nE "3\.12|py312"`.
- **Node 24** is in `services/api/Dockerfile`, `.github/workflows/frontend.yaml`,
  `.github/workflows/copilot-setup-steps.yml`, `README.md` and `docs/development.md`.
- `.agents/pesudev-skills` updates itself (`.agents/pesudev-skills/ask-pesu/docs/ci-cd.md`).

## Verify

1. `run-checks`.
1. The api with `ENV=test`, then the real pipeline on one question, if you have the keys.
1. **Build and start both images** (`run-locally`, "Docker"). Both install the same file, and no
   check on the PR builds either.
1. In the PR: what changed and why, what the changelog says about breaking changes, and what was not
   run.
