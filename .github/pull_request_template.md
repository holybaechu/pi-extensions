## Why

<!-- What problem does this solve, and for whom? -->

## What changed

<!-- Describe the user-visible behavior or contributor workflow. -->

## Verification

<!-- List the checks you ran and anything reviewers should try. -->

## Checklist

- [ ] The title and commits follow the [commit conventions](https://github.com/holybaechu/pi-extensions/blob/main/CONTRIBUTING.md#commits-and-branches).
- [ ] Shipped changes have a version bump and changelog entry, or the PR has the `skip-release` label.
- [ ] The Pi peer range covers any new requirements.
- [ ] `pnpm run format` and `uv run --project bench ruff format` leave nothing to commit.
