# Changelog

## [0.1.0]

First release.

- `/loop [interval] <prompt>` runs a prompt now and then every interval. With no interval, the agent paces itself, and it can wait on an event such as a CI run finishing.
- The `loop` skill finds the session's wake mechanism at run time: a recurring scheduler, a one-shot wakeup such as pstack's `schedule_wakeup`, or a background job that wakes the agent. When the session has none, the agent says so and does not fake a loop with a blocking sleep.
- The agent loads the skill when a message or another skill mentions `/loop` or the loop skill, including `/loop until <condition>` in the middle of a prompt.
- Bare `/loop` runs pi-loop even when another extension, such as pstack, also registers `/loop`. An empty `/loop` shows the usage line without a model call.
- The behaviour matches Grok Build's `/loop`. The README lists the differences.
