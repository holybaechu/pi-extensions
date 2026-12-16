# Changelog

## [0.1.0]

First release, synced with upstream pstack [v0.9.188](https://github.com/michael-denyer/pstack-claude/tree/v0.9.188).

- Ships pstack's skills and its four agents. pi-subagents runs the agents, and `pstack:<name>` still names each one. A skill's `general-purpose` child runs as pi-subagents' `delegate`.
- Adds pstack's session mandate and the `pstack-models.md` override sheet to the system prompt at every agent start.
- `skills/poteto-mode/references/pi-tools.md` maps the skills' Claude Code tools to pi-subagents' `subagent` tool, pi-loop's `/loop`, and pi-jobs' wakes.
- `scripts/sync.ts` rebuilds the package from an upstream release, and a scheduled workflow opens a pull request for each new one.
