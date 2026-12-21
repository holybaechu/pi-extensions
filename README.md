# Pi extensions

Five packages for the [Pi coding agent](https://pi.dev). Pick the one that fits the task.

| I want Pi to… | Start with | Example |
|---|---|---|
| Run a command and tell me when it finishes | [pi-jobs](extensions/pi-jobs) | Start the test suite in the background and report failures. |
| Keep checking until something changes | [pi-loop](extensions/pi-loop) + [pi-jobs](extensions/pi-jobs) | `/loop 5m check CI until all checks pass` |
| Use shell pipelines with MCP and extension tools | [pi-shellmode](extensions/pi-shellmode) | Fetch three pages and return only the install commands. |
| Drop old output from the model's context | [pi-palimpsest](extensions/pi-palimpsest) | Keep the failing assertion, drop the log, preserve the original in history. |
| Use Cursor's pstack workflows | [pi-pstack](extensions/pi-pstack) | `/how Where does this app check permissions?` |

## Try a loop without installing anything permanently

Start an interactive session with Pi 1.8.0 or later:

```sh
pi -e npm:@holybaechu/pi-loop -e npm:@holybaechu/pi-jobs
```

Then type this in Pi:

```text
/loop 1m run git status --short and report any changes
```

Pi checks now and again every minute. Type `/jobs` to see the schedule or `stop` to end the loop. **pi-loop** interprets the request; **pi-jobs** brings it back when Pi is idle. Closing the session cancels the schedule.

To keep both packages for future sessions:

```sh
pi install npm:@holybaechu/pi-loop
pi install npm:@holybaechu/pi-jobs
```

## Development

[Run the extensions from source](CONTRIBUTING.md) · [Compare benchmark runs](bench/README.md) · [Report an issue](https://github.com/holybaechu/pi-extensions/issues)

Writing an extension? [pi-settings](libs/pi-settings) validates your section of `settings.json`. [pi-shell](libs/pi-shell) gives you the shell, command and environment Pi would use. Both are libraries, not Pi extensions. The private `libs/pi-test` package runs real Pi sessions against a simulated model.

[GPL-3.0-only](LICENSE). The upstream pstack files in pi-pstack are MIT-licensed.
