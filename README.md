# pi-extensions

Extensions for the [Pi](https://pi.dev) coding agent. Each one is its own npm package with its own version and changelog.

| Package | What it does |
|---|---|
| [@holybaechu/pi-shellmode](extensions/pi-shellmode) | Call Pi tools from the shell. Pipe them, loop them, run them in parallel. |
| [@holybaechu/pi-palimpsest](extensions/pi-palimpsest) | Let the agent cut its own context, so long sessions cost less. The session keeps every original. |
| [@holybaechu/pi-loop](extensions/pi-loop) | Repeat a prompt on an interval or at the agent's own pace, through whatever wake mechanism the session has. |
| [@holybaechu/pi-jobs](extensions/pi-jobs) | Let the agent wake itself later with scheduled prompts and background jobs that report back. |
| [@holybaechu/pi-pstack](extensions/pi-pstack) | pstack's skills and agents from Cursor's plugins, with pi-subagents running the subagents and pi-loop running `/loop`. A pull request moves it to each new upstream commit. |

Three packages under `libs/` are shared by the others rather than installed into Pi:

- [@holybaechu/pi-settings](libs/pi-settings) reads and checks an extension's key of Pi's `settings.json`.
- [@holybaechu/pi-shell](libs/pi-shell) tells an extension what Pi's bash tool would run, so its own commands run in the same shell, prefix and env.
- `libs/pi-test`, which is private, opens a real Pi session on a faux model for the extensions' tests.

Install one with `pi install npm:@holybaechu/<package>`. See [CONTRIBUTING.md](CONTRIBUTING.md) to work on them.

Licensed under [GPL-3.0-only](LICENSE). pi-pstack also carries upstream pstack's MIT-licensed skills.
