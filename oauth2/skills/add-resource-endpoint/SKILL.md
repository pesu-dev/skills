---
name: add-resource-endpoint
description: Add or change a read-only PESU Academy resource under /api/v1 in PESU OAuth2 - the dispatcher call, the listed fields, the scope, the route, the proxy list, the docs and the tests. Use when apps need new student data, when a field is missing or wrong, or when a pending resource can be turned on.
---

# Adding or changing a resource

Read `.agents/pesudev-skills/oauth2/docs/academy.md` and the scope table of
`docs/superpowers/specs/2026-10-23-resource-api-and-scopes-design.md`.

## 1. Know the answer before you map it

You need the call (`action`, `mode`, `menuId`) and a real answer with data in it. Without one, the
resource is `pending: true` and answers 501. **Do not guess field names**: the first guesses here
were wrong. "Looking at a real answer" in `.agents/pesudev-skills/oauth2/docs/academy.md` says how
to get one, and what never to write down.

Decide which fields leave the server. Each has to be something the scope's words cover. Leave out
the student's name and ids, other people's data, and links that carry a signature unless they are
the point.

## 2. The seven places

1. **`RESOURCES`** in `src/lib/academy/resources.ts`: `id`, `scope`, `action`, `mode`, `menuId`,
   `fields`, and where needed `semester`, `params`, `rows` or `filter`. Add the id to `ResourceId`,
   and a new `menuId` to `MENU`.

1. **The scope** in `src/lib/oidc/scopes.ts`: add the path to `claims` of an existing one, or a new
   scope (`change-scopes`).

1. **The route**, `src/app/api/v1/<name>/route.ts`:

   ```ts
   import { createResourceHandler } from '@/lib/api/resource-route';

   export const dynamic = 'force-dynamic';

   export const GET = createResourceHandler('attendance', ['semester']);
   ```

   The second argument lists the allowed parameters, a third the required ones. A new parameter
   needs a pattern in `QUERY_RULES` in `src/lib/api/resource-route.ts`.

1. **`RESOURCE_ENDPOINTS`** in `src/proxy.ts`, with the first part of the path.

1. **`RESOURCE_DOCS`** in `src/app/docs/docs-data.ts`, with an invented sample in which every field
   occurs.

1. **Tests**: `ROUTES` in `tests/unit/app/routes/resource-routes.test.ts`, and the mapping in
   `tests/unit/lib/academy/resources.test.ts`.

1. **The spec**: the call, the date it was checked, what was seen, and what is still open.

## 3. The shape of a row

- Names are `camelCase`, and the same thing has the same name everywhere: `courseId`, `code`,
  `name`, `semester`.
- List every key PESU Academy uses for a field, the best one first. A blank counts as missing.
- A missing value is left out. Never send 0, an empty string or "N/A" for it.
- Dates and times follow `.agents/pesudev-skills/oauth2/docs/api-contract.md`. Use `istDate` and
  `clockTime`.
- Text goes through `decodeEntities`, or `htmlToText` when it is HTML. Apps must be able to show it
  as plain text.
- Sort in the server if the order means something.

A new field is not a breaking change. Renaming, removing or retyping one is.

## 4. Prove it

- The mapping, on an invented answer with the shape of the real one: a full row, a row with gaps, no
  rows, and **a row with extra private keys, which must not come out**.
- The route: 400 for a bad parameter, 403 without the scope, 401 after the consent is withdrawn.
  `tests/unit/lib/api/resource-api.test.ts` and `tests/integration/resource-api.test.ts` have the
  pattern.
- `/docs` shows the endpoint, and "Try it" sends the right request (`test-in-browser`).
- Against PESU Academy only if the human gave you a login for it. Otherwise say in the PR that it
  was not checked, and leave the resource `pending`.
