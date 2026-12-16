<h1 align="center">pi-loop</h1>

<p align="center">Repeat a prompt in a Pi session on a fixed interval, or at a pace the agent picks.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-loop"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-loop"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-loop/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.10.0 or later" src="https://img.shields.io/badge/pi-1.10.0%2B-6f42c1"></a>
</p>

pi-loop adds a `/loop` command and a `loop` skill. Skills and prompts written for Grok Build's `/loop`, or for Claude Code's `loop` skill, work on Pi with it. pi-loop does not schedule anything itself. The skill tells the agent to use whatever wake mechanism the session already has.

## Try it

```bash
pi -e npm:@holybaechu/pi-loop        # this session only
pi install npm:@holybaechu/pi-loop   # every session
```

You need Pi 1.10.0 or later, plus an extension that lets the agent wake itself (see [Wake mechanisms](#wake-mechanisms)).

## Usage

```text
/loop [interval] <prompt>
```

| You type | What happens |
|---|---|
| `/loop 5m /foo` | Runs `/foo` now, then every 5 minutes. When `/foo` is an extension command, the wake mechanism runs it, first as soon as the turn ends if the mechanism can fire at once, otherwise at the first wake |
| `/loop 30s check status` | Runs `check status` now, then every 30 seconds, or at the mechanism's shortest delay if that is longer |
| `/loop check deploy every 5m` | Same as `/loop 5m check deploy` |
| `/loop run tests every 10 minutes` | Unit words become `s`, `m`, `h` or `d` |
| `/loop check the CI run` | No interval, so the agent paces itself. It runs the prompt now and picks each next delay, or waits on an event such as the CI run finishing, with a long time-based fallback |
| `/loop` | Shows `Usage: /loop [interval] <prompt>` |
| `stop` | The agent cancels what it armed and says that the loop stopped |

`/skill:loop <args>` does the same as `/loop <args>`. The agent also loads the skill when a message or another skill mentions `/loop` or the loop skill, such as `/loop until done` in the middle of a prompt or a babysit skill that says "use the loop skill to pace re-checks". `until <condition>` is a stop condition. The loop paces itself and stops when the condition holds.

## Wake mechanisms

The skill names capabilities, not tools. At run time the agent checks which tools its session has and uses the first kind it finds:

1. A recurring scheduler, such as Grok Build's `scheduler_create` or a cron-style tool.
2. A one-shot wakeup, such as a `schedule_wakeup` tool. The agent arms the next wake on every wake.
3. A background job that starts a turn when it prints a marker line or exits, such as a shell with `notify_on_output` or a Pi extension that runs background jobs. The marker line carries the prompt.

Each mechanism's limits apply, such as a shortest delay, a single pending wakeup, a cap on wakes per job, an expiry, or woken turns that may only read. The agent reads them from the tool's description, works within them, and tells you when one changes what you asked for or would end the loop early. A session with none of these cannot loop. The agent then says so and offers to run the prompt once. It does not fake a loop with a foreground `sleep`. `pi -p` runs end when the prompt is done, so they cannot loop either.

## Tested with

These schedulers were tested live on Pi 1.10.0 with Claude Haiku 4.5, one at a time, with pi-loop and nothing else. None of them is required. Any extension that can start a turn later works the same way.

None of them runs an extension command stored as a loop prompt: they deliver it as text, and the agent cannot run an extension command itself. A prompt that is a skill or prompt template, such as `/loop 5m /skill:review`, works with all of them, because the agent reads its file. To loop an extension command, use a scheduler that delivers its prompt as typed input.

- **[pi-schedule-prompt](https://www.npmjs.com/package/pi-schedule-prompt) 0.5.1** (`schedule_prompt`). Fixed loops work: one interval job, the first wake one interval later, no second run at startup, and `stop` removes the job. `/loop … until done` works. It refuses to add a job from a turn that a job started. Updating a one-shot job that has already fired reports success but leaves the job disabled, so self-paced loops tend to stop after their first wake. Use a fixed interval with it.
- **[@lexiupon/pi-scheduler](https://www.npmjs.com/package/@lexiupon/pi-scheduler) 0.4.0** (`schedule_task`, `cancel_scheduled_task`). Fixed loops work, and so does `/loop … until done`. Wakes arrive with a header above the prompt. The agent sometimes arms a shell job with a follow-up prompt instead of a prompt job. That works for prompts that run one command. Self-paced loops work with one-shot jobs.
- **[pi-schedule](https://www.npmjs.com/package/pi-schedule) 0.6.1** (`schedule`). Jobs outlive the session and fire in later sessions, in this project or in every project. Woken turns default to `tier=read_only`, which blocks `bash`, edits, tools it does not know, and cancelling the job. Loops that run commands need `tier=mutate`, and Haiku kept the default. Its shortest interval is one minute, and its shell jobs do not wake the agent unless `wakeOn` says so.
- **[pi-background](https://www.npmjs.com/package/pi-background) 0.4.18** (`bg_run` with `wake_on`, `bg_kill`). Fixed loops work as a `while true; do sleep 60; echo <marker>; done` job, and `stop` kills it. Self-paced loops and `until` loops work through a watcher job. It wakes the agent at most 10 times per job, so a fixed loop on one job stops after its tenth wake unless the agent starts a new job. It also wakes the agent once more after 10 minutes without output, and refuses commands that start with `sleep N;`.

### pi-scheduler registers its own /loop

[pi-scheduler](https://www.npmjs.com/package/pi-scheduler) 0.3.2 loads on Pi 1.10.0, with a warning about its `@sinclair/typebox` dependency. It registers a `/loop` command of its own. When both packages are installed, Pi renames the two commands `/loop:1` and `/loop:2` in load order, and a typed `/loop` matches neither. The text then reaches the agent as an ordinary message. The agent loads the loop skill because the message mentions `/loop`, and arms the loop with whatever scheduler the session has. An empty `/loop` reaches the agent too, instead of showing the usage line. To pick one command, type its numbered name, or use `/skill:loop`.

## Compatibility with Grok Build's /loop

The skill's text is written for this package. Its behaviour follows the `loop` skill in Grok Build 2.0.21, so a prompt or skill written for Grok behaves the same way here.

These match:

- The argument forms: an interval first (`5m`, `30s`, `2h`, `1d`) or last (`every 5m`, `every 10 minutes`, `every hour`), unit words converted to short units, and no interval for self-pacing.
- The usage line for an empty `/loop`.
- Fixed mode. The agent arms one wake source, checks that it started, runs the prompt once right away, and gets the first tick one interval later, so the prompt never runs twice at startup.
- Self-paced mode. The agent runs the prompt now, arms an event watcher when the next run waits on an event, and arms a time-based wake as the last step. With a watcher, the time-based wake is a long fallback. Before it starts a watcher, the agent checks that the watcher's commands are installed, and it polls with a sleep when one is missing.
- Wake payloads. A background job prints a line with a unique marker and the prompt as JSON, and the agent reads the newest one. When a watcher's marker line and its exit both arrive, the agent acts on the marker.
- The confirmation when the loop starts, a short update on each tick, and a stop that cancels everything it armed, arms nothing more, and says why it stopped.
- One loop per purpose, never duplicates.

These differ on purpose:

- **The agent can load the skill itself.** Grok's skill sets `disable-model-invocation: true`. On Pi that flag hides the skill from the agent, and other skills, such as a babysit skill or an autopilot playbook, tell the agent to use the loop skill or to arm a `/loop`. Those callers need the agent to find it. The skill tells the agent to start a loop only when the user, or a skill or prompt the user invoked, asks for one.
- **Any wake mechanism.** Grok's skill uses `notify_on_output` shells. This one picks a scheduler, a one-shot wakeup or a background job, whichever the session has, and says so when it has none.
- **`/loop` with no prompt never reaches the model.** The extension shows the usage line itself. In live tests, Claude Haiku 4.5 read an empty skill expansion as documentation and summarized the skill instead of printing the usage line. `/skill:loop` with no arguments still goes to the model, and the skill tells it to print the usage line.
- **Stop conditions and caller phrasing.** The skill also reads `until <condition>`, "dynamic mode" and cadence words such as "hourly" in instructions from other skills. When the next iteration needs no waiting, the agent does it in the same turn instead of arming a wake.
- **Limits come from the mechanism.** Grok Build raises fixed intervals under 60 seconds to 60 and ends recurring loops after 7 days. pi-loop sets no limit of its own. The agent follows the limits of the mechanism it uses and tells you when one applies.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-loop/LICENSE)
