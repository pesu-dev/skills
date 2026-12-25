# Conventions

Match the code around you. There is no formatter, so a diff that reformats is noise: leave lines you
did not need to change.

## TypeScript

- Strict TypeScript, checked by `pnpm typecheck`, and ESLint with the Next.js rules (`pnpm lint`).
  Fix the type or the code. Do not add `any`, `@ts-ignore` or an ESLint disable to get past them.
- Two spaces, single quotes, semicolons, trailing commas. Imports from `src/` use `@/`.
- Files are `kebab-case`, components and types `PascalCase`, functions `camelCase`, constants
  `UPPER_SNAKE`.
- `snake_case` for stored fields and for what OAuth or the resource API's errors define
  (`redirect_uri`, `error_description`). `camelCase` for the rows of the resource API and the bodies
  of `/api/internal`.
- Validate at the edge, then trust the type. The environment goes through `ConfigSchema`; nothing
  else reads `process.env` unless it already does.
- Return errors in the shape of that kind of route
  (`.agents/pesudev-skills/oauth2/docs/api-contract.md`). Throw the named errors in `src/lib`, and
  turn them into responses in the route.
- Keep route files thin: read the request, check, call `src/lib`, answer.

## Size

The smallest change that does the job. The maintainer sends back extra layers, options nobody asked
for, and helpers with one caller. Reuse what is there: look in `src/lib` and `src/components/ui`
before you write a helper or a component.

## Comments

Say why, in a line or two, where the code cannot: a rule from an RFC (cite the section), an oddity
of PESU Academy, or why the obvious way is wrong. Exported functions in `src/lib` have a short
`/** */`. Do not describe what the next line does, number the steps, or decorate with banners.

## Pages

- **Look**: the tokens in `src/app/globals.css` are the same as in pesu-auth's playground, so the
  two sites look like one family. Use them through Tailwind (`bg-surface`, `text-muted`,
  `border-line`). Never write a colour in a component, and check light and dark.
- **Type**: Georgia for headings (`display`), Arial for text, monospace capitals for small labels
  (`eyebrow`) and buttons.
- **Shape**: thin borders, small radii, the dot grid behind. No gradients or glass, and no movement
  beyond colour and opacity.
- **Size**: phones first. The layout changes at `min-[701px]`.
- **Components**: a page is a server component. Put `'use client'` only on the part that has state.
- **Access**: a label for every input, a name for every icon button, a visible focus ring, and
  everything usable from the keyboard. `prefers-reduced-motion` and `prefers-reduced-transparency`
  are honoured in `src/app/globals.css`.

## Words

Students read the consent screen, developers read `/docs`. For both: short sentences, plain words,
and no promise the code does not keep.

- Say what is shared and what is stored. "Your email registered on PESU Academy", not "your email".
- "PESU Academy" is the site students sign in to. "CLIs and devices", not TVs or kiosks.
- The project is unofficial. Never suggest that PES University runs it or approves an app.
- Messages of `/api/internal` are shown to people as they are: say what to do next.
- Dates and times follow the "Dates" section of
  `.agents/pesudev-skills/oauth2/docs/api-contract.md`.

## Tests, commits, versions

`.agents/pesudev-skills/oauth2/docs/testing.md`, `open-pull-request` and `bump-version`.
