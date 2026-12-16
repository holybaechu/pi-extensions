# Changelog

## [0.1.1]

- Its peer dependency on Pi is `>=1.2.0`, the oldest Pi its tests pass on, rather than any version. npm warns when you install it into an older Pi.

## [0.1.0]

First release.

- `/loop [interval] <prompt>` runs a prompt now and then every interval. With no interval, the agent paces itself, and it can wait on an event such as a CI run finishing.
- The `loop` skill finds the session's wake mechanism at run time: a recurring scheduler, a one-shot wakeup, or a background job that wakes the agent. When the session has none, the agent says so and does not fake a loop with a blocking sleep.
- The agent loads the skill when a message or another skill mentions `/loop` or the loop skill, including `/loop until <condition>` in the middle of a prompt.
- An empty `/loop` shows the usage line without a model call.
- The agent reads each mechanism's limits from its tool description: a shortest or longest delay, an expiry, a cap on wakes per job, an extra wake for a quiet job, refused commands, woken turns that may only read, and jobs that outlive the session. It works within them and says when one would end the loop early.
- A self-paced `/loop <prompt>` runs the prompt and arms its next run in the same turn. `/loop` keeps the word `/loop` in front of the arguments it passes to the skill, so the agent reads them as a loop request and not as a task to do once.
- An extension command as the loop prompt repeats on a recurring wake. Its first run comes as soon as the turn ends when the wake mechanism can fire at once, and at the first wake otherwise.
- A watcher checks that its commands are installed, polls with a sleep when one is missing, and never loops without a sleep or a blocking wait.
- The agent checks each arming, on every wake too, and arms nothing new on a recurring job's wakes.
- A loop started from a mid-prompt `/loop` instruction stores the work without the `/loop` words, so a wake does not ask for another loop.
- The behaviour matches Grok Build's `/loop`. The README lists the differences.
