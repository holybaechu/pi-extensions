# Pi extensions

Choose an extension for the [Pi coding agent](https://pi.dev).

| Package | What you can do |
|---|---|
| [pi-jobs](extensions/pi-jobs) | Run tests in the background and get a summary when they finish. |
| [pi-loop](extensions/pi-loop) | Repeat a prompt on a schedule or until CI passes. Use pi-jobs or another scheduler. |
| [pi-shellmode](extensions/pi-shellmode) | Pipe output from MCP servers and Pi tools into commands like `grep` and `jq`. |
| [pi-palimpsest](extensions/pi-palimpsest) | Trim old logs from the model's context without deleting them from session history. |
| [pi-pstack](extensions/pi-pstack) | Use Cursor's pstack skills to trace code, compare implementations, or review a change. |

## Try pi-loop and pi-jobs for one session

In a Git repository, start an interactive session with Pi 1.8.0 or later:

```sh
pi -e npm:@holybaechu/pi-loop -e npm:@holybaechu/pi-jobs
```

Then type this in Pi:

```text
/loop 1m run git status --short and report any changes
```

Pi runs `git status --short` now and every minute. Type `/jobs` to see the schedule. Type `stop` to cancel it. Closing the session also cancels the schedule.

To keep both packages for future sessions:

```sh
pi install npm:@holybaechu/pi-loop
pi install npm:@holybaechu/pi-jobs
```

## Development

[Run the extensions from source](CONTRIBUTING.md) · [Compare benchmark runs](bench/README.md) · [Report an issue](https://github.com/holybaechu/pi-extensions/issues/new/choose) · [Code of conduct](CODE_OF_CONDUCT.md)

[pi-settings](libs/pi-settings) validates your section of `settings.json`. [pi-shell](libs/pi-shell) gives you the shell, command and environment Pi would use.

[GPL-3.0-only](LICENSE). The upstream pstack files in pi-pstack are MIT-licensed.
