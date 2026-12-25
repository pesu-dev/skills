---
name: navigate-codebase
description: Find where something happens in ask-pesu, or follow a flow end to end (a question, a stream event, a setting, an indexed comment, a deploy). Use when you need to know which files matter before changing or explaining something.
---

# Finding your way around ask-pesu

Start with the repository map in `AGENTS.md`, then the page of `docs/` for the area. Then read the
code: the module docstrings of `services/api/app/rag.py` and `services/db/app/app.py` describe their
whole flow.

## Where to read, by question

| You want to know                 | Read, in order                                                                                                  |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| How a question becomes an answer | `docs/pipeline.md`, then `generate` and `retrieve` in `services/api/app/rag.py`                                 |
| Why a thread was or was not used | `retrieve`, `rerank`, `rank` and `format_docs` in `services/api/app/rag.py`                                     |
| What the client receives         | `docs/api.md`, `services/api/app/models/response/ask.py`, `askStream` in `services/api/frontend/src/lib/api.ts` |
| What the UI does with it         | `docs/frontend.md`, `services/api/frontend/src/pages/Index.tsx`, `services/api/frontend/src/components/chat/`   |
| What a setting does              | `docs/configuration.md`, then `git grep -n "<key>" services/api/app/rag.py`                                     |
| What the model is told           | `rag.prompts` in `services/api/conf/config.yaml`, and `shorten_query` for the title prompt                      |
| How a comment gets indexed       | `docs/ingestion.md`, then `listen_comments` and `index_comment` in `services/db/app/app.py`                     |
| What a stored point contains     | `docs/collection-contract.md`, `conf/collection.yaml`                                                           |
| Why the service will not start   | `docs/failure-handling.md`, then the message's text in the code                                                 |
| What happens on quota errors     | `quota_refusal` in `services/api/app/rag.py`, `services/api/app/quota.py`, `ask` in `services/api/app/app.py`   |
| What CI or a deploy does         | `docs/ci-cd.md`, `.github/workflows/`, `.github/actions/deploy-space/action.yml`                                |
| Why it is built this way         | `docs/decisions/README.md`, then `git log -S '<name>' -- <file>` and the PR it names                            |

## Searching

```bash
git grep -n "<name>" -- services scripts conf docs      # tracked files only: no node_modules, no builds
git log -S '<text>' --oneline -- <path>                 # the commit that added or removed it
```

- Two packages are called `app`. Say which: `services/api/app/contract.py` or
  `services/db/app/contract.py`.
- `services/api/frontend/src/components/ui/` is generated component code. The app's own components
  are in `services/api/frontend/src/components/chat/`, with
  `services/api/frontend/src/components/AppSidebar.tsx` next to it.
- A definition is not proof that something is used. Search for its caller.

## Output

The files and functions involved in order, what passes between them, and any pair from
`.agents/pesudev-skills/ask-pesu/docs/contracts.md` on the path.
