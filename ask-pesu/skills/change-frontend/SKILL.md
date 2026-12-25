---
name: change-frontend
description: Change ask-pesu's React frontend in services/api/frontend - chat screen, stream handling, sources, markdown, sidebar, stored conversations, themes, dependencies on shadcn/ui - and check it by looking at it against canned answers. Use for any UI change or UI bug.
---

# Changing the frontend

Read `docs/frontend.md`. Work with canned answers, which need no credentials: the api with
`ENV=test`, and `npm run dev` (`run-locally`).

## Where things are

| Part                                                 | File                                                                              |
| ---------------------------------------------------- | --------------------------------------------------------------------------------- |
| Sending, streaming, retrying, "Think longer", naming | `services/api/frontend/src/pages/Index.tsx`                                       |
| Reading the stream                                   | `askStream` in `services/api/frontend/src/lib/api.ts`                             |
| Conversation and message types                       | `services/api/frontend/src/lib/chat-store.ts`                                     |
| Saving to the browser                                | `services/api/frontend/src/lib/chat-persistence.ts`                               |
| Messages, sources, composer, welcome screen          | `services/api/frontend/src/components/chat/`                                      |
| Generic components from shadcn/ui                    | `services/api/frontend/src/components/ui/`                                        |
| Colours and themes                                   | `services/api/frontend/src/index.css`, `services/api/frontend/tailwind.config.ts` |

## Rules

- **Conversations live only in the visitor's browser**
  (`docs/decisions/0009-conversations-in-the-browser.md`). Nobody can migrate them for you. A new
  field on a stored type is optional and has a fallback, and a renamed key loses every conversation.
  Load an old conversation before and after your change.
- **`token` events arrive faster than the page can draw.** `Index.tsx` applies them once per frame.
  Do not set state per token.
- The stream handling in `Index.tsx` exists twice, for a new question and for "Think longer". Change
  both.
- **Model output and Reddit text are untrusted.** They go through `ReactMarkdown` without raw HTML.
  Do not add `rehype-raw` or `dangerouslySetInnerHTML`. A link that opens a new tab has
  `rel="noopener noreferrer"`.
- URLs to the api are relative.
- Every control works from the keyboard and has a name. Colours come from the theme's variables, so
  that both themes work.
- Look in `services/api/frontend/src/components/ui/` and `package.json` before adding a component or
  a package. The bundle is already large.
- A changed event or field starts on the server: `change-api`.

## Verify

```bash
cd services/api/frontend
npm run typecheck && npm test && npm run build
npm run lint                                  # no more problems than on dev
```

Then look at it. A type check does not show a broken layout. With `ENV=test`: a new question, a
follow-up, "Think longer", stopping an answer half way, reloading the page, the sources (one recent,
one old), LaTeX and lists, light and dark, and about 375 px wide. Stop the api to see the error
state. The canned answer always succeeds, so for `error` events change `test_stream()` temporarily,
and put it back.

Put a before and after screenshot in the PR, taken with `ENV=test`, so that no real conversation is
in it. If you cannot run a browser, say that the page was not looked at.
