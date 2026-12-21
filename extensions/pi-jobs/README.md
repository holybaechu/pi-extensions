<h1 align="center">pi-jobs</h1>

<p align="center">Run a command in the background or schedule a follow-up in the same Pi session.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-jobs"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-jobs"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-jobs/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.8.0 or later" src="https://img.shields.io/badge/pi-1.8.0%2B-6f42c1"></a>
</p>

## Try it

Start an interactive session:

```sh
pi -e npm:@holybaechu/pi-jobs
```

In a project with an `npm test` script, ask Pi:

```text
Run npm test in the background. When it finishes, summarize any failures.
```

You can keep working. When the tests finish, Pi gets the exit status and the last 20 lines of output. If Pi is busy, the notification waits until the turn ends.

For a timer, ask Pi to remind you to check the deploy in 10 minutes. To repeat a prompt until a condition holds, add [pi-loop](https://www.npmjs.com/package/@holybaechu/pi-loop).

## Check or cancel a job

Type `/jobs` to list jobs and timers. Use the ID in the list to cancel one. For example, `/jobs cancel j1` stops a job and `/jobs cancel w1` cancels a timer. Neither command calls the model.

Keep the session open. Closing the session or running `/reload` stops all jobs and timers. To load pi-jobs in future sessions, run `pi install npm:@holybaechu/pi-jobs` in your terminal.

## Tools

| Agent tool | Behavior |
|---|---|
| `schedule_wake` | Send `prompt` once after `delay` or repeat at interval `every`. Set `max_fires` to limit repeats and `label` to name the timer. |
| `start_job` | Run `command` in Pi's bash environment. Set `notify_pattern` to wake on matching output as well as exit. |
| `list_jobs` | List timers and jobs. Pass an `id` for the prompt or the command, log path and last 20 lines. |
| `cancel_job` | Cancel a timer or stop a job and its process tree by `id`. |

## When a wake arrives

A wake starts a follow-up only when Pi is idle. If three intervals pass during one turn, Pi receives one wake with a count of missed intervals.

Use durations like `30s`, `5m`, `1h30m` or `1d`. Repeating timers start after one interval. For an immediate first run after the current turn, set `fire_now` on a repeating timer or `delay: "0s"` on a one-shot.

A plain prompt includes a marker so the model can distinguish it from a new request:

```text
[Wake w1 "deploy-check": every 5m, fire 3.] You scheduled this prompt earlier. It is not a new message from the user.

check the deploy status
```

For a registered slash command, pi-jobs sends the marker separately. Pi receives the command as if you typed it. This works for extension commands, templates, and `/skill:name`. Put the timer name in `label` because Pi treats text after the command as arguments. Unknown commands arrive as plain prompts.

Use `every` to repeat an extension command. The command doesn't start a model turn that could schedule another wake.

## Background jobs

`start_job` returns immediately. It writes stdout and stderr to a log in the system temp directory. Pass the job ID to `list_jobs` for the log path and the last 20 lines.

`notify_pattern` matches a regular expression against each line. Pi groups matches over one second and reports up to 20 lines per notification. The notification includes the job ID and the number of omitted lines. Quiet jobs never time out. There's no limit on notifications per job.

Pi reports the exit code or signal unless you stopped the job or `list_jobs` already reported the exit.

On Linux and macOS, cancellation sends `SIGTERM` to the process group, then `SIGKILL` after three seconds. On Windows, `taskkill /T /F` stops the shell and its children. It can't stop a detached child after the shell exits.

## Herdr

To show job counts in the [Herdr](https://herdr.dev) Agent sidebar, add `$jobs` to a row:

```toml
[ui.sidebar.agents]
rows = [
	["state_icon", "machine", "workspace", "tab"],
	["agent", "$jobs"],
]
```

In a Herdr pane, pi-jobs uses `HERDR_BIN_PATH` or looks up `herdr` on `PATH`. The count clears when no jobs or timers remain. If Pi crashes, the count expires within two minutes.

## Limits

Quitting Pi or running `/new`, `/resume`, `/fork`, or `/reload` cancels timers, stops jobs, and deletes logs. After `/reload`, Pi lists what stopped so you can restart it.

`schedule_wake` and `start_job` require a session that stays open. They return an error in `pi -p`, `pi --mode json`, and child sessions with `PI_SUBAGENT_CHILD=1`.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-jobs/LICENSE)
