<h1 align="center">pi-loop</h1>

<p align="center">Repeat a prompt in Pi on a schedule or until a condition is met.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-loop"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-loop"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-loop/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.2.0 or later" src="https://img.shields.io/badge/pi-1.2.0%2B-6f42c1"></a>
</p>

```text
/loop 5m check CI on the current branch until all checks pass
```

Pi checks immediately, then every five minutes. Type `stop` to cancel early. Leave out `5m` and the agent decides when to check again.

## Try it

pi-loop adds the command and skill. A scheduler starts the next turn. If you don't have a scheduler, use [pi-jobs](https://www.npmjs.com/package/@holybaechu/pi-jobs). The pair requires Pi 1.8.0 or later.

Start an interactive session with both packages:

```sh
pi -e npm:@holybaechu/pi-loop -e npm:@holybaechu/pi-jobs
```

To use both packages in future sessions, run:

```sh
pi install npm:@holybaechu/pi-loop
pi install npm:@holybaechu/pi-jobs
```

With pi-jobs, `/jobs` lists pending checks. Closing the session or running `/reload` cancels them. Other schedulers may keep running across sessions.

## Usage

```text
/loop [interval] <prompt>
```

| Example | When it runs |
|---|---|
| `/loop 30s check the build log for errors` | Now, then every 30 seconds. |
| `/loop run tests every 10 minutes` | Same as `/loop 10m run tests`. |
| `/loop check the deploy until it finishes` | Now, then on an event or after a delay the agent chooses. |
| `/loop 1h /skill:review src/` | Now, then hourly, if you have a `review` skill. |

Use `s`, `m`, `h`, or `d` for intervals, or end the prompt with a phrase like `every hour`. `/loop` alone shows usage. `/skill:loop` accepts the same arguments.

## Wake mechanisms

The agent looks for a recurring scheduler first. If none is available, it tries a one-shot timer, then a background job that can start a turn. Without any of these, the agent offers to run the prompt once. `pi -p` exits too soon to loop.

If you omit the interval, the agent can wait for an event such as a CI run finishing. It also sets a timer in case the event never arrives.

### Repeat an extension command

Use pi-jobs or another scheduler that sends commands as typed input. For example, `/loop 5m /jobs` runs `/jobs` after the current turn and every five minutes after that. A scheduler without immediate delivery waits one interval before the first run.

Extension commands don't start model turns. Use a recurring scheduler because the agent won't get a turn to reset a one-shot timer.

## Tested with

These observations are from Pi 1.10.0 with Claude Haiku 4.5 and one scheduler at a time. All four deliver prompts as text, so use them for ordinary prompts, skills and templates, not extension commands.

| Scheduler | What to watch for |
|---|---|
| [pi-schedule-prompt](https://www.npmjs.com/package/pi-schedule-prompt) 0.5.1 | Prefer fixed intervals. A scheduled turn can't add a job, and updating a fired one-shot can leave it disabled. |
| [@lexiupon/pi-scheduler](https://www.npmjs.com/package/@lexiupon/pi-scheduler) 0.4.0 | Fixed and self-paced checks worked. The agent sometimes scheduled a shell job instead of a prompt. |
| [pi-schedule](https://www.npmjs.com/package/pi-schedule) 0.6.1 | Jobs persist. Minimum interval: one minute. The default `read_only` tier blocks shell commands, edits and cancellation. Use `tier=mutate` for those. Shell jobs need `wakeOn`. |
| [pi-background](https://www.npmjs.com/package/pi-background) 0.4.18 | Up to 10 wakes per job. Also wakes after 10 quiet minutes. Rejects commands starting with `sleep N;`. |

### Resolve a command conflict

The unscoped [pi-scheduler](https://www.npmjs.com/package/pi-scheduler) 0.3.2 also registers `/loop`. Pi numbers the commands `/loop:1` and `/loop:2` in load order. Use `/skill:loop` to select this skill.

## Compatibility with Grok Build's /loop

The [skill](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-loop/skills/loop/SKILL.md) follows Grok Build 2.0.21's argument syntax and scheduling behavior. Unlike Grok, it lets other skills invoke it and takes interval and expiry limits from the scheduler. It also understands `until`, "dynamic mode" and cadence words such as "hourly" in playbooks. If the next step needs no waiting, the agent can do it in the same turn.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-loop/LICENSE)
