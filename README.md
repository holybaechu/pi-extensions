# pi-extensions

Extensions for the [Pi](https://pi.dev) coding agent. Each one is its own npm package with its own version and changelog.

| Package | What it does |
|---|---|
| [@holybaechu/pi-shellmode](packages/pi-shellmode) | Call Pi tools from the shell. Pipe them, loop them, run them in parallel. |
| [@holybaechu/pi-palimpsest](packages/pi-palimpsest) | Let the agent prune and rewrite its own context. The session keeps every original. |
| [@holybaechu/pi-loop](packages/pi-loop) | Repeat a prompt on an interval or at the agent's own pace, through whatever wake mechanism the session has. |
| [@holybaechu/pi-jobs](packages/pi-jobs) | Let the agent wake itself later with scheduled prompts and background jobs that report back. |

Install one with `pi install npm:@holybaechu/<package>`. See [CONTRIBUTING.md](CONTRIBUTING.md) to work on them.

Licensed under [GPL-3.0-only](LICENSE).
