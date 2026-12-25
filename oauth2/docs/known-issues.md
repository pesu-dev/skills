# Known issues

Things that look wrong because they are. Do not copy them, trust them or fix them on the side: each
is a change of its own. When one is fixed, delete its line here (`update-agent-skills`). Never add a
security problem: this repository is public.

## In the code

- `src/app/oauth2/revoke/route.ts` has its own copy of `parseTokenRequestParams`, called
  `parseParams`. A change to how clients send their credentials has to be made in both.
- `checkAdmin` is written twice, in the two admin routes.
- `sessionCookieTtlSeconds` in `src/lib/config.ts` is not used. The sign-in route sets 1800 itself,
  in two places.
- `hashToken` in `src/lib/crypto/hash.ts` is only another name for `sha256Hex`, and only its test
  uses it.
- `src/proxy.ts` sets `x-client-ip`, `x-user-sub` and `x-user-name`, and nothing reads them. Its
  second export, `middleware`, is the old name; Next.js uses `proxy`.
- A decided `production_requests` document stores the same time and admin twice, as `resolved_at`
  and `resolved_by_sub`, and as `reviewed_at` and `reviewer_sub`.
- Old documents in `refresh_tokens` are never removed. The collection has no TTL index, and adding
  one has to keep revoked tokens long enough to notice that one is used again.
- The proxy asks for a sign-in on every path that starts with `/portal`, `/admin` or `/settings`, so
  on a new page such as `/portal-help` too.
- `/docs` tells the developer of a device app to use a public client, but every app made in the portal
  has a secret. Only a document changed by hand has `token_endpoint_auth_method: none`.
- `.githooks/post-merge` never installs packages after a pull. It looks at staged files, and there
  are none by then. Run `pnpm install` when `pnpm-lock.yaml` changed.

## In comments and docs

- `docs/superpowers/specs/2026-09-03-oidc-authorization-server-design.md` describes the first build:
  FastAPI on Cloud Run, httpx, and settings in `src/config.py`. The product decisions in it hold.
  The stack, the paths and the code layout do not.
- `docs/plans/` is history. Its architecture document says so at the top.
- `.env.example` mentions Cloud Run. The app runs on Render.
- `tests/README.md` names routes without their prefix (`/token` for `/oauth2/token`) and calls the
  components Apple-style. It is right about which file tests what.
- `.githooks/install.sh` says that the pre-commit hook runs Vitest. It runs the type check and
  ESLint.
- The sample discovery document in `/docs` leaves out `client_secret_basic`, which works.
- The sample key in `/docs` has the `kid` `pesu-oidc-active-key`. The real one is `pesu-key-1`, or
  what `TOKEN_SIGNING_KEY_ID` says.
