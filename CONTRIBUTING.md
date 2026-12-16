# Contributing

Install [mise](https://mise.jdx.dev) and run `mise install` at the repo root to get the Node, pnpm, and uv versions that CI uses. Without mise, install Node 24, [pnpm](https://pnpm.io/installation) and [uv](https://docs.astral.sh/uv/).

Each extension is a package under `extensions/`, and the code they share is a package under `libs/`. Run these from the repo root for every package, or from a package's directory for that one:

```bash
pnpm install
pnpm run typecheck
pnpm run build
pnpm test           # every package's unit tests and faux-model sessions
pnpm run pi         # in a package's directory: Pi with that extension loaded from src/
```

To use your checkout as an installed package, run `pi install ./path/to/pi-extensions/extensions/<name>`.

Run `pnpm run format` and `uv run --project bench ruff format` before you commit. CI checks that Biome and Ruff leave the code as it is.

Each extension's peer dependency on Pi is `>=` the oldest Pi its tests pass on. The tests run on the catalog's Pi in `pnpm-workspace.yaml`. `node scripts/pi-compat.ts floor` runs each package on its oldest Pi, and `node scripts/pi-compat.ts latest` runs all of them on the newest. CI runs both. When a change needs a newer Pi, raise the package's range in the same pull request.

Shellmode's PowerShell tests run on Windows only. CI runs every suite on Windows and Linux. macOS has no test runs yet, so a report from it is welcome.

To check a change against real models, use the shared bench: [bench/README.md](bench/README.md) covers the harness and its commands, and each package's `bench/README.md` its tiers and results. `uv run --project bench pytest` runs the bench's tests.

## Commits and branches

Write commit messages as [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): summary`. The scope is the package without its `pi-` prefix, or `bench` for the shared benchmark. Leave it out for a change to the repo itself.

```text
feat(shellmode): add a timeout flag to the shellmode command
fix(palimpsest): keep a tool result whose call stays
fix(bench): stop the watchdog after the last run
```

Name branches `type/short-description` with the same types, such as `feat/tool-timeout` or `fix/watchdog-exit`.

Types: `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`.

## Releases

To release a package, bump `version` in its `package.json` and add a `## [<version>]` section to its `CHANGELOG.md` in the same pull request. Each push to main runs the Release workflow, which runs CI on that commit and then `scripts/release.ts`, which publishes each package whose version is not on npm yet and creates a GitHub release tagged `<package>@<version>` with the changelog section. It fails when the section is missing.

npm trusts the workflow through [trusted publishing](https://docs.npmjs.com/trusted-publishers), so the repository holds no npm token. A new package must be published once by hand before npm can trust the workflow for it:

```bash
npm login
node scripts/release.ts --dry-run   # packs every unpublished package and shows what would happen
node scripts/release.ts
npm trust github @holybaechu/<package> --file release.yml --repo holybaechu/pi-extensions --allow-publish --yes
```
