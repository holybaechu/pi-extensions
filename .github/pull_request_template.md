## Why

<!-- What problem this solves, for whom. -->

## What changed

<!-- The behavior a user or contributor sees now. -->

## Checklist

- [ ] The title and each commit read `type(scope): summary`, with the scope a package without `pi-`, `bench`, or none.
- [ ] Each package whose shipped files changed has a new version and a filled-in changelog section (`node scripts/bump.ts <package> patch|minor|major`), or the pull request has the `skip-release` label.
- [ ] A change that needs a newer Pi raises the package's peer range.
- [ ] `pnpm run format` and `uv run --project bench ruff format` leave nothing to commit.
