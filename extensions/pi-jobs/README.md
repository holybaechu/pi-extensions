<h1 align="center">pi-jobs</h1>

<p align="center">Scheduled wakes and background jobs that let the Pi agent wake itself later in the same session.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-jobs"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-jobs"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-jobs/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.10.0 or later" src="https://img.shields.io/badge/pi-1.10.0%2B-6f42c1"></a>
</p>

The agent can send a prompt back to its own session after a delay or on an interval. It can also run a shell command in the background and be woken when the command prints a line it is waiting for, or when the command exits. Each wake arrives only when the session is idle, so a wake never cuts into a turn. A wake can carry a slash command, and the command runs as if you typed it.

pi-jobs is a wake mechanism that pi-loop's `/loop` can use, but neither package depends on the other. Any skill or prompt can use the tools.

## Try it

```bash
pi -e npm:@holybaechu/pi-jobs        # this session only
pi install npm:@holybaechu/pi-jobs   # every session
```

You need Pi 1.10.0 or later.

## Tools

| Tool | What it does |
|---|---|
| `schedule_wake` | Sends `prompt` back every `every` until it is cancelled or has fired `max_fires` times, or once after `delay`. `label` names the wake. Returns a wake id such as `w1`. |
| `start_job` | Runs `command` in the background in the bash tool's shell and logs its output to a file. Returns a job id such as `j1`. With `notify_pattern`, output lines that match the regular expression wake the agent. The job's exit always wakes the agent. |
| `list_jobs` | Lists the session's wakes and jobs. With an `id`, it shows a wake's prompt, or a job's command, log path and last 20 output lines. |
| `cancel_job` | Cancels a wake, or kills a job and every process the job started. |

Durations look like `30s`, `5m`, `1h30m` or `1d`. There is no shortest delay. `delay: "0s"`, or `fire_now` on a recurring wake, fires as soon as the current turn ends.

`/jobs` shows you the same list as `list_jobs`. `/jobs cancel <id>` cancels a wake or kills a job without a model call.

## When a wake arrives

A wake fires only while Pi is idle. A fire that comes due during a turn waits until the turn ends. A recurring wake that misses several ticks during one long turn fires once, and the wake message says how many ticks it folded in. Wakes never pile up. The first fire of a recurring wake comes one full interval after it is scheduled. To fire once at the start as well, set `fire_now`.

A wake with a plain prompt arrives as a message from pi-jobs:

```text
[Wake w1 "deploy-check": every 5m, fire 3.] You scheduled this prompt earlier. It is not a new message from the user.

check the deploy status
```

The marker tells the model that the prompt is its own scheduled work, not a new request from you.

A wake whose prompt starts with a slash command runs that command as if you typed it. That works for an extension command, a prompt template and `/skill:name`. Pi runs a command only when a user message starts with it, so pi-jobs sends the stored prompt unchanged, byte for byte, as a user message of its own. Before it, pi-jobs adds a marker message that names the wake. Text after the command becomes the command's arguments, so name the wake with `label`, not in the prompt. A prompt that starts with `/` but names no command in the session arrives as a plain prompt.

An extension command starts no turn for the agent. A one-shot wake that runs one therefore leaves the agent no turn in which to schedule the next wake. To repeat an extension command, use `every`.

## Background jobs

`start_job` returns at once. The command's stdout and stderr go to a log file in the system temp directory, and `list_jobs` with the job's id shows the last 20 lines.

- **Matching output.** Each output line is tested against `notify_pattern`. Matches are collected for one second and then delivered as one wake, with the job id and the matching lines. One wake shows at most 20 lines and says how many it left out.
- **Exit.** When the job exits, the agent gets its exit code or signal and its last 20 output lines.
- **Kill.** `cancel_job` kills the job's whole process tree. On Linux and macOS, it sends SIGTERM to the job's process group, then SIGKILL after 3 seconds. On Windows, it runs `taskkill /T /F` on the job's shell. A job killed with `cancel_job` or `/jobs cancel` does not wake the agent when it exits.
- **Seen exits.** When `list_jobs` shows that a job exited, the job's exit wake is cancelled, because the agent already knows.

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

pi-jobs runs `herdr` from `HERDR_BIN_PATH`, which Herdr sets in its panes, or from `PATH`. A report Herdr does not take is dropped. The token expires after two minutes unless pi-jobs refreshes it, so a Pi process that dies without clearing it leaves nothing behind for long.

## Limits

- **One session.** Wakes and jobs belong to the session that made them. When the session ends, pi-jobs cancels every wake, kills every job and deletes the logs. Quitting, `/new`, `/resume` and `/fork` all end the session.
- **`/reload`.** `/reload` ends wakes and jobs too, because it replaces the extension. After the reload, pi-jobs posts a message that lists what ended, so the agent can schedule or start it again.
- **Print and JSON mode, and child agents.** `pi -p` and `pi --mode json` exit when the run ends, and a parent agent ends its child agents the same way, so nothing could fire. In these modes, `schedule_wake` and `start_job` return an error. pi-jobs detects a child agent by `PI_SUBAGENT_CHILD=1`, which pi-subagents sets in every process that runs one.
- **Windows.** On Windows, `taskkill /T` follows the process tree from the job's shell. A process that the shell started in the background and left behind after the shell exited is out of that tree's reach.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-jobs/LICENSE)
