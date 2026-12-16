# pi-extensions

Extensions for the [Pi](https://pi.dev) coding agent. Each one is its own npm package with its own version and changelog.

| Package | What it does |
|---|---|
| [@holybaechu/pi-shellmode](packages/pi-shellmode) | Call Pi tools from the shell. Pipe them, loop them, run them in parallel. |
| [@holybaechu/pi-palimpsest](packages/pi-palimpsest) | Let the agent prune and rewrite its own context. The session keeps every original. |
| [@holybaechu/pi-loop](packages/pi-loop) | Repeat a prompt on an interval or at the agent's own pace, through whatever wake mechanism the session has. |
| [@holybaechu/pi-jobs](packages/pi-jobs) | Let the agent wake itself later with scheduled prompts and background jobs that report back. |
| [@holybaechu/pi-pstack](packages/pi-pstack) | pstack's skills and agents from Cursor's plugins, with pi-subagents running the subagents and pi-loop running `/loop`. A pull request moves it to each new upstream commit. |

Two packages are shared by the others rather than installed into Pi:

- [@holybaechu/pi-settings](packages/pi-settings) reads and checks an extension's key of Pi's `settings.json`.
- `packages/pi-test`, which is private, opens a real Pi session on a faux model for the extensions' tests.

Install one with `pi install npm:@holybaechu/<package>`. See [CONTRIBUTING.md](CONTRIBUTING.md) to work on them.

Licensed under [GPL-3.0-only](LICENSE). pi-pstack also carries upstream pstack's MIT-licensed skills.
