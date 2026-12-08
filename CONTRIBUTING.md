# Contributing

Install [mise](https://mise.jdx.dev) and run `mise install` to get the Node and pnpm versions that CI uses. Without mise, install Node 24 and [pnpm](https://pnpm.io/installation).

```bash
pnpm install
pnpm run pi         # Pi with the extension loaded from src/
pnpm run typecheck
pnpm test           # unit tests of the diff, and sessions with a faux model
```

To use your checkout as an installed package, run `pi install ./path/to/pi-palimpsest`.

CI runs the suite on Windows and Linux. macOS has no test runs yet, so a report from it is welcome.

## Commits and branches

Write commit messages as [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): summary`, where the scope is optional.

```text
feat: report the tokens an edit saved
fix(edit): keep a tool result whose call stays
```

Name branches `type/short-description` with the same types, such as `feat/token-estimate` or `fix/result-pairing`.

Types: `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`.
