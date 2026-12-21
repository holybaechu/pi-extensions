# Contributing

Everyone who takes part follows the [code of conduct](CODE_OF_CONDUCT.md).

## Run locally

From the repository root, install [mise](https://mise.jdx.dev) and run:

```sh
mise install
pnpm install
pnpm run typecheck
pnpm run build
pnpm test
```

Without mise, install Node 24, [pnpm](https://pnpm.io/installation) and [uv](https://docs.astral.sh/uv/). The workspace contains extensions in `extensions/` and shared packages in `libs/`.

To test one extension and open it in Pi:

```sh
cd extensions/pi-shellmode
pnpm test
pnpm run pi
```

To keep using a checkout, run `pi install ./path/to/pi-extensions/extensions/<name>`.

## Before opening a pull request

- Run `pnpm run format` and `uv run --project bench ruff format` from the root. CI checks both.
- `pnpm test` runs unit tests and Pi sessions with a simulated model. For benchmark changes, run `uv run --project bench pytest`. [The benchmark guide](bench/README.md) covers real-model runs, which require approval.
- If your change requires a newer Pi, raise the package's peer dependency in the same PR. CI tests the version in `pnpm-workspace.yaml`, each package's minimum (`node scripts/pi-compat.ts floor`) and the latest (`node scripts/pi-compat.ts latest`).
- CI runs on Linux and Windows. Shellmode's PowerShell tests run on Windows only. Please mention any manual macOS testing.
- Check the [release rules](#releases) if you changed a published package, including its README.

## Commits and branches

Write commit messages as [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): summary`. The scope is the package without its `pi-` prefix, or `bench` for the shared benchmark. Leave it out for a change to the repo itself.

```text
feat(shellmode): add a timeout flag to the shellmode command
fix(palimpsest): keep a tool result whose call stays
fix(bench): stop the watchdog after the last run
```

Name branches `type/short-description` with the same types, such as `feat/tool-timeout` or `fix/watchdog-exit`.

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`. Dependabot's commits use the scope `deps`.

The Pull request workflow checks the title and every commit with `scripts/check-commits.ts`. Run `node scripts/check-commits.ts origin/main HEAD` to check yours before you push. Pull requests merge with a merge commit, so each commit lands on main as written.

Main takes changes only through pull requests. Its ruleset requires the `ci` and `pr` checks, and a merged branch is deleted.

## Sync pi-pstack with Cursor

Run these commands from `extensions/pi-pstack`:

```bash
pnpm run sync                       # build from the pinned commit
pnpm run sync --latest              # pin the newest commit that touches those directories
pnpm run sync --commit <full sha>   # pin one commit
```

`upstream.json` pins a [cursor/plugins](https://github.com/cursor/plugins) commit. Tests, packing and `pnpm run pi` rebuild `skills/`, `agents/`, `docs/` and `vendor/` from that commit and `overlay/`. The first build fetches upstream files; later builds use `node_modules/.cache/pi-pstack/`.

Edit `overlay/`, not generated files. Its worktree audit patch checks Pi sessions before marking a worktree safe to delete. Sync fails on an unmapped agent field, a skill name collision or a patch that no longer applies.

Moving the pin bumps the patch version and updates the changelog. The daily [sync workflow](https://github.com/holybaechu/pi-extensions/blob/main/.github/workflows/pstack-sync.yml) opens or updates a PR and dispatches CI. Submit overlay fixes separately: sync rebuilds its branch from main.

## Releases

Changes to shipped files, **including package READMEs**, require a version bump and changelog entry. To defer publication, apply the `skip-release` label to the PR. Tests, benchmarks, unshipped docs and dev-only manifest fields don't trigger a release.

1. Run `node scripts/bump.ts <package> patch|minor|major` in the PR. Use the commit scope for `<package>`, for example `node scripts/bump.ts shellmode patch`.
2. Rewrite the generated `CHANGELOG.md` section for users. The script starts with `feat`, `fix` and `perf` commits since the previous release. Don't leave a `TODO`.
3. The PR workflow checks versions with `scripts/check-versions.ts` and previews packages with `node scripts/release.ts --dry-run`.

After a push to main passes CI, `scripts/release.ts` publishes versions missing from npm and creates GitHub releases tagged `<package>@<version>` with the corresponding changelog entries.

### First release of a new package

npm trusts the workflow through [trusted publishing](https://docs.npmjs.com/trusted-publishers), so the repository holds no npm token. A new package must be published once by hand before npm can trust the workflow for it:

```bash
npm login
node scripts/release.ts --dry-run   # packs every unpublished package and shows what would happen
node scripts/release.ts
npm trust github @holybaechu/<package> --file release.yml --repo holybaechu/pi-extensions --allow-publish --yes
```
