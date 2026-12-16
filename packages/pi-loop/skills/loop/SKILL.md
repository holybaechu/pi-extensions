---
name: loop
description: Repeat a prompt or slash command in this session, every fixed interval or at a pace the agent chooses, through whatever wake mechanism the session provides (for example /loop 10m /review). Read it before acting whenever a message or skill contains /loop anywhere (such as "/loop until done" mid-sentence), names the loop skill, or asks for recurring or self-paced re-checks, a tick, a heartbeat, or repeating until a condition holds.
---

# Loop

The user wants a prompt to keep coming back without retyping it. You run it now and arm something in this session that brings it back later. The loop lives until the user tells you to stop it, or until its stop condition holds.

Start a loop only when the user asked for one, directly or through a prompt, skill or playbook they invoked. Never start one on your own initiative.

## 1. Read the request

A loop request reaches you in one of two ways:

- **As arguments**, `[interval] <prompt>`, after `/loop` or `/skill:loop`.
- **As an instruction** in a prompt, skill or playbook, such as `/loop until done` in the middle of a message, "use the loop skill to pace re-checks", or "arm an hourly tick as a `/loop` in dynamic mode". The loop's prompt is then the work that instruction describes, stated so that it makes sense on its own when a wake brings it back. For example: "re-check PR 42's CI and review comments and act on them". Leave the `/loop` instruction out of it, so that a wake does not read as a request for another loop.

Find three things in the request: the interval, the prompt, and any stop condition.

### Arguments

- **Nothing given.** Reply with exactly `Usage: /loop [interval] <prompt>` and nothing else. Arm nothing.
- **Interval first.** A first word like `30s`, `5m`, `2h` or `1d` is the interval, and the rest is the prompt: `5m /foo`, `30s check status`, `2h run report`.
- **Interval last.** A closing `every <n> <unit>` or `every <unit>` is the interval, and the text before it is the prompt: `check deploy every 5m`, `run tests every 10 minutes`, `check deploy status every hour`. A unit with no number means one of it.
- **No interval.** The whole text is the prompt, and the loop is self-paced (section 3b). An `every` that does not close the text, as in `check every file`, belongs to the prompt.
- **An interval with no prompt** gets the usage line too.

Write the interval in short units. `sec`, `second` and `seconds` become `s`; `min`, `minute` and `minutes` become `m`; `hr`, `hour` and `hours` become `h`; `day` and `days` become `d`. So `every 10 minutes` is `10m` and `every hour` is `1h`.

The prompt can be a slash command or a skill, such as `/foo` or `/skill:review src/`. Keep it exactly as typed. To run a skill (`/skill:name`) or a prompt template yourself, read its file and follow it. Any other slash command is an extension command. You cannot run it yourself, and it is not a shell command, so never pass it to a shell. Only a wake that delivers it as typed input runs it, its first run included (section 3c).

### Instructions from a prompt or skill

- **`until <condition>`** is a stop condition, not an interval: `/loop until done`, `/loop until the diff is zero`. With no interval, the loop is self-paced. Check the condition after every run, and stop the loop the first time it holds (section 5). When the condition refers to something stated elsewhere, such as "done means the tests pass", use that statement.
- **"Dynamic mode"** or **"self-paced"** means section 3b, even if the instruction also names a cadence. A cadence named with it, such as an hourly tick, sets the starting delay for the self-paced wakes.
- **A cadence word on its own**, such as "hourly", "every few minutes" or "re-check every 5m", is a fixed interval. "Hourly" is `1h`, and "daily" is `1d`.
- **An interval the calling skill tells you to choose**, as in "pick the interval from what you're watching", is yours to set. Choose it and say what you chose.

If you can do the next iteration now, without waiting for time to pass or for something outside the session, do it in this turn. A wake is for work that has to wait. For example, "`/loop` until the diff is zero" with nothing to wait for means fixing and re-checking right now until the diff is zero.

## 2. Find a way to wake up

A loop needs something that starts a new turn for you later, after this turn ends. Look at the tools this session actually has and read their descriptions. Tool names vary between hosts, so judge each one by what it does. Use the first of these that the session offers:

1. **A recurring scheduler.** It sends a prompt on a cadence until you cancel it, like `scheduler_create` or a cron-style tool. This is the best fit for a fixed interval.
2. **A one-shot wakeup.** It sends a prompt once after a delay, like `schedule_wakeup`. You arm the next one on every wake.
3. **A background job that wakes you.** It runs a shell command in the background and starts a turn when the command prints a line you named or when it exits, like a shell with `notify_on_output` or an extension that runs background jobs. The command sleeps, then prints a marker line that carries the prompt (see section 4).

A background process that cannot start a turn does not count. `nohup sleep 300 &` in a plain shell wakes nobody. If nothing qualifies, or the tool refuses to schedule here (some hosts refuse in a one-shot or print-mode run), tell the user in one line that this session cannot wake itself, so you cannot loop the prompt. Offer to run it once now. Never fake a loop with a foreground `sleep`, a blocking poll, or a turn that waits.

Each mechanism has its own limits. Read the tool's description and parameters for them before you arm anything. A mechanism may:

- have a shortest or a longest delay;
- expire jobs, or stop waking you after a set number of wakes per job;
- wake you when a job has printed nothing for a while, because it takes the job for stuck;
- refuse some commands, such as a background job that starts with `sleep`;
- hold one wakeup at a time, so that a new call overwrites the last;
- refuse to arm a job from a turn that a job started, or let such a turn only read;
- keep jobs after the session ends and fire them in later sessions or other projects.

Work within these limits. Choose options that make each wake start a turn that can do the prompt's work and stop the loop, and that keep the job to this session when the mechanism allows it. Tell the user when a limit changes the request or would end the loop early:

- Below the shortest delay, raise the interval to it and say so.
- Above the longest delay, arm the longest. On a wake that comes before the interval is up, re-arm for the time left and do not run the prompt.
- If the mechanism expires jobs or caps their wakes, say when this loop would end. Where the mechanism lets you, re-arm before that point so that the loop keeps going.
- A wake that reports a quiet job, rather than one that carries your prompt, is not a run. Check the job and do not run the prompt.
- If it holds one wakeup at a time, a new loop replaces the old one. Say that it does.
- If no option avoids a limit that breaks the loop, such as wakes that may not run what the prompt needs, say so and offer to run the prompt once.

## 3. Arm and run once

Before you arm anything, look for a loop you already armed for the same purpose: in this conversation, in the scheduler's job list, or among running background jobs. If one is running, keep it or replace it. Never run two loops for the same purpose.

Both modes arm the next run in the same turn that runs the prompt. A turn that runs the prompt and ends without arming anything has not started a loop.

Check every arming, at the start and on each wake. The tool must return success, and the job must show a next run time; list the jobs when the reply does not show one. Some tools report success when they update a job that already fired and will not fire again. A background job must start cleanly and print nothing early. Keep the job ID or process ID so that you can cancel it.

### 3a. Fixed interval

1. Arm one wake source at the interval. Its first wake must come one full interval from now, not at once, unless the prompt is an extension command (section 3c). A scheduler that also fires on creation, or a background job that prints before it sleeps, would run the prompt twice at startup.
2. Check that the arming worked.
3. Run the prompt now. For an extension command, the wake source runs it (section 3c).
4. Confirm in two or three lines. Name the interval, say that the prompt has already run once, say when the first wake comes, and say that it repeats every interval until the user says stop or the stop condition holds.

With a one-shot wakeup, arm the next wake on every wake, as section 4 says.

### 3b. Self-paced

For an extension command, follow section 3c instead.

1. Run the prompt now.
2. Work out what should trigger the next run: time passing, or something you can observe. A CI check finishing, a git ref moving, a file changing, and a line appearing in a log are observable.
3. If the next run waits on an event and the session can wake on a background job, start one watcher. It waits for the event and then prints the marker line. A watcher that is still running from an earlier pass stays as it is. Do not start a second one. Before you start one, check with `command -v` that each command it calls is installed. When one is missing, such as `inotifywait`, poll instead: test the condition, sleep, and repeat. Every pass of a watcher's loop must block or sleep, so that a failing command cannot make it spin.
4. As the last step of the turn, arm one time-based wake that fires once. On a scheduler, that is a one-shot job, not a recurring one. With a watcher running, this wake is only the safety net, so choose a long delay and keep idle wakes rare. Without a watcher, the delay is the pace, so pick the time when a fresh result is likely to be worth reading.
5. Confirm in two or three lines. Say that you are pacing yourself, whether a watcher drives it and what it waits for, the delay you chose and why, the stop condition if there is one, and that the prompt has already run.

### 3c. An extension command as the prompt

You cannot run an extension command, so the wake mechanism must run it every time, the first time too. Read the tool's description to learn whether it delivers its prompt as typed input. If no mechanism here does, tell the user that this session cannot loop the command.

- Arm a recurring wake, even when the loop is self-paced. A wake that runs the command starts no turn for you, so nothing would arm the next one-shot wake. When self-paced, choose the interval and say what you chose.
- For the first run, use the mechanism's way to fire right away, such as an option that also fires at once, or a one-shot wake with a zero or the shortest delay. The command then runs as soon as this turn ends. Say so when you confirm.
- If the mechanism cannot fire right away, say that the first run comes at the first wake, one interval from now.

## 4. What a wake carries, and what to do on one

Arm each wake so that it explains itself. A conversation can be compacted between wakes, so the wake must not depend on your memory of setting it up. Pick a short label for the purpose, like `deploy-check`. Use it to find duplicates and to name the job, such as `Loop every 10m: run tests`.

- **For a scheduler or a one-shot wakeup**, the prompt you hand it is the user's prompt first, word for word, so a host that runs slash commands in wake prompts still treats it as one. When the prompt is a slash command, store the command alone and put the label and cadence in the job's name or description, because text after a command becomes its arguments. Otherwise, after a blank line, add a note in brackets with the label, the cadence, the stop condition if there is one, and how to re-arm: `[loop deploy-check, every 5m, until the deploy is live. After running, arm the next wake (one-shot only). Stops when the user says stop.]`.
- **For a background job**, the wake shows you the job's output, not a prompt. Make the job print a marker line that starts with a unique tag, like `PI_LOOP_deploy-check`, followed by the prompt as JSON: `PI_LOOP_deploy-check {"prompt":"check deploy status"}`. Have the job print nothing else, and wake only on lines that start with that tag. Write the job in the user's shell, for example `while true; do sleep 300; echo ...; done` in bash, or a loop around `Start-Sleep` in PowerShell.

On each wake:

A recurring job keeps firing by itself. On its wakes, arm nothing new; a second job would run the prompt twice per interval.

1. Read the prompt from the wake. For a background job, read the newest marker line. The prompt may differ from one wake to the next. If the wake shows a slash command as text rather than its result, the mechanism did not run it. Follow a skill or prompt template from its file. For an extension command, tell the user that this mechanism cannot run it, and offer to stop the loop.
2. For a one-shot wakeup on a fixed interval, arm the next wake first, so that a slow or failing run does not end the loop.
3. Run the prompt.
4. If the stop condition holds, stop the loop (section 5) and arm nothing. Otherwise, when self-paced, arm the next time-based wake, check that it took (section 3), and start a new watcher only when the old one has exited.
5. Report briefly: what you found and what changed since the last run, plus when the next run comes. Do not repeat the setup.

A watcher can wake you twice for one event: once for its marker line and once when it exits. Act on the marker and ignore the exit.

## 5. Stopping

When the user asks you to stop, or the loop's stop condition holds:

1. Cancel everything you armed. Delete the scheduler job, cancel the pending wakeup, and kill each background job and watcher by its ID. If the host reports a background job's completion, collect that report now, so that it does not wake you later.
2. Arm nothing more. If a wake was already on its way, ignore it when it arrives and do not re-arm.
3. Tell the user it stopped and give the reason, for example because they asked, because its stop condition holds, or because the mechanism expired it.

## The request

Text after this skill in the same message is a loop request, not a task to do once. It holds the arguments, `[interval] <prompt>`, with `/loop` in front when the `/loop` command sent it. Start that loop now. Run the prompt, and arm the next run before this turn ends. With no interval, the loop is self-paced, and it still needs a wake.
