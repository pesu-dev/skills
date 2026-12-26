# pesu-dev: shared conventions

These rules apply to every pesu-dev repository. A project's own `AGENTS.md` adds to them and wins
where the two disagree.

## Contributing

- Clone `pesu-dev/<repo>` itself and push your branch there: forks are not accepted. Pull requests
  come **from a branch of the repository** that is not `dev` or `main`, and **target `dev`**
  (`main` in repositories without a `dev` branch, such as pesu-dev/skills and pesu-dev/actions).
  In repositories with a `dev` branch, `main` is advanced only by the production workflow. Each
  repository's PR origin check (`source.yaml`, or a job in its CI workflow) fails any PR that breaks
  this.
- Branch names are shared by everyone who contributes, so make them specific
  (`<type>/<short-slug>`, such as `fix/token-expiry`), and push only to your own branches.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/): `feat:`,
  `fix:`, `docs:`, `style:`, `refactor:`, `test:`, `chore:`.
- Fill in the repository's `.github/PULL_REQUEST_TEMPLATE.md` rather than writing a free-form
  description.
- Every new issue, in any repository, goes on the organisation's project board,
  [PESU Dev Megaboard](https://github.com/orgs/pesu-dev/projects/4). Check that it is there after
  creating it, and add it if it is not.
- Reviewers come from `.github/CODEOWNERS`. Do not edit it to route around a review.

## Tooling

- Python projects use [uv](https://docs.astral.sh/uv/). Install with `uv sync` and run everything
  through `uv run`. Never `pip install` into the environment by hand.
- Linting and formatting is ruff, run through pre-commit: `uv run pre-commit run --all-files`
  runs the same hooks CI does. Run it before declaring a change done.
- Do not commit `.env`. Every variable a service needs is documented in `.env.example`; update it
  when you add one.

## Agent skills

`AGENTS.md` and the skills in `.agents/skills` come from the
[pesu-dev/skills](https://github.com/pesu-dev/skills) repository, mounted as a git submodule at
`.agents/pesudev-skills`. Do not edit `AGENTS.md` or `.agents/` in a project
repository: open a pull request against pesu-dev/skills instead. The same goes for files a project
generates from them, such as GitHub Copilot's custom agents in `.github/agents/`: rerun the
project's generator instead of editing them by hand.
