# Changelog

## [0.2.1]

- A job runs as Pi's bash tool would run its command: after the `shellCommandPrefix` setting, with Pi's bin dir on PATH, and with this session's `PI_SESSION_ID` and other `PI_*` variables. A job started by a subagent used to see the variables of the Pi that started it, and ran without the prefix. pi-jobs gets this from `@holybaechu/pi-shell`, a new dependency.

## [0.2.0]

- In a Herdr pane, pi-jobs reports its running jobs and pending wakes as the pane's `jobs` metadata token, such as `⚙ 1 job · ⏰ 2 wakes`, and clears it when none are left. Add `$jobs` to a row of Herdr's Agent sidebar to see it.

## [0.1.2]

- Its peer dependency on Pi is `>=1.8.0`, the oldest Pi its tests pass on, rather than any version. npm warns when you install it into an older Pi.

## [0.1.1]

- pi-jobs detects a child agent by `PI_SUBAGENT_CHILD=1`, which pi-subagents sets in every child process, rather than by `PI_SUBAGENT_PARENT_SESSION`, which it leaves out when the parent session has no id.

## [0.1.0]

First release.

- `schedule_wake` sends a prompt back to the session once after a delay, or on an interval until it is cancelled or reaches `max_fires`.
- A wake arrives only while the session is idle. Ticks that a recurring wake misses during a turn fold into one fire.
- A wake whose prompt starts with a slash command reaches Pi unchanged as typed input, so the command runs as if the user typed it. A plain prompt arrives in a message that marks it as the wake.
- `start_job` runs a shell command in the background, logs its output, and wakes the agent on output lines that match a pattern and when the command exits.
- `cancel_job` cancels a wake or kills a job's whole process tree, and a killed job's exit wakes nobody. `list_jobs` lists wakes and jobs and shows a job's output tail.
- `/jobs` lists wakes and jobs for the user, and `/jobs cancel <id>` cancels one.
- Wakes and jobs end with the session. `/reload` ends them too and says what it ended. Print mode, JSON mode and child agents refuse both tools.
