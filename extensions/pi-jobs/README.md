<h1 align="center">pi-jobs</h1>

<p align="center">Run a command in the background or schedule a follow-up in the same Pi session.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-jobs"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-jobs"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-jobs/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.8.0 or later" src="https://img.shields.io/badge/pi-1.8.0%2B-6f42c1"></a>
</p>

## Try it

```sh
pi -e npm:@holybaechu/pi-jobs       # this session only
pi install npm:@holybaechu/pi-jobs  # future sessions
```

In an interactive session, ask Pi:

```text
Run npm test in the background. When it finishes, summarize any failures.
```

Keep working while the tests run. Pi gets the exit status and the last 20 lines of output when it's idle. For a timer instead, try “In 10 minutes, remind me to check the deploy.”

Type `/jobs` to see what's pending. Use `/jobs cancel j1` for a job or `/jobs cancel w1` for a timer, substituting the ID from the list. Neither command calls the model.

**Keep the session open.** Quitting, switching sessions or running `/reload` ends the jobs and timers. For a `/loop` command with stop conditions, add [pi-loop](https://www.npmjs.com/package/@holybaechu/pi-loop).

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

If the prompt starts with a registered slash command, pi-jobs sends the marker separately and passes the prompt unchanged as typed input. This works for extension commands, templates and `/skill:name`. Put the timer name in `label`: text after the command becomes arguments. Unknown commands arrive as plain prompts.

Use `every` to repeat an extension command. The command itself doesn't start a model turn that could schedule another wake.

## Background jobs

`start_job` returns at once. The command's stdout and stderr go to a log file in the system temp directory, and `list_jobs` with the job's id shows the last 20 lines.

- **Matching output.** Each output line is tested against `notify_pattern`. Matches are collected for one second and then delivered as one wake, with the job id and the matching lines. One wake shows at most 20 lines and says how many it left out.
- **Exit.** When the job exits, the agent gets its exit code or signal and its last 20 output lines.
- **Kill.** `cancel_job` kills the job's whole process tree. On Linux and macOS, it sends SIGTERM to the job's process group, then SIGKILL after 3 seconds. On Windows, it runs `taskkill /T /F` on the job's shell. A job killed with `cancel_job` or `/jobs cancel` does not wake the agent when it exits.
- **Duplicate notifications.** If `list_jobs` reports an exit, pi-jobs cancels the pending exit notification.

pi-jobs has no cap on wakes per job and no timeout for quiet jobs. A command that starts with `sleep` runs like any other.

## Herdr

When Pi runs in a [Herdr](https://herdr.dev) pane, pi-jobs reports its running jobs and pending wakes to that pane as the `jobs` metadata token, such as `⚙ 1 job · ⏰ 2 wakes`. The token clears when none are left and when the session ends. Herdr's default Agent sidebar shows no metadata tokens, so add `$jobs` to a row to see it:

```toml
[ui.sidebar.agents]
rows = [
  ["state_icon", "machine", "workspace", "tab"],
  ["agent", "$jobs"],
]
```

pi-jobs runs `herdr` from `HERDR_BIN_PATH`, which Herdr sets in its panes, or from `PATH`. Failed updates are dropped. If Pi crashes, the token expires within two minutes.

## Limits

- **One session.** Wakes and jobs belong to the session that made them. When the session ends, pi-jobs cancels every wake, kills every job and deletes the logs. Quitting, `/new`, `/resume` and `/fork` all end the session.
- **`/reload`.** `/reload` ends wakes and jobs too, because it replaces the extension. After the reload, pi-jobs posts a message that lists what ended, so the agent can schedule or start it again.
- **Print and JSON mode, and child agents.** `pi -p` and `pi --mode json` exit when the run ends, and a parent agent ends its child agents the same way, so nothing could fire. In these modes, `schedule_wake` and `start_job` return an error. pi-jobs detects a child agent by `PI_SUBAGENT_CHILD=1`, which pi-subagents sets in every process that runs one.
- **Windows.** On Windows, `taskkill /T` follows the process tree from the job's shell. A process that the shell started in the background and left behind after the shell exited is out of that tree's reach.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-jobs/LICENSE)
