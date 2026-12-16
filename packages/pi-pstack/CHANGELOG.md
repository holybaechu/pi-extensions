# Changelog

## [0.1.0]

First release, built from pstack 0.15.51 ([cursor/plugins@aa9d1df](https://github.com/cursor/plugins/tree/aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb/pstack)).

- Ships pstack's skills, each as a `/<skill>` command, and its `poteto-agent` and `comment-sicko` agents. pi-subagents runs the agents, and a skill's `generalPurpose` child runs as pi-subagents' `delegate`.
- `skills/poteto-mode/references/pi-tools.md` maps the Cursor tools, model slugs and paths that pstack names to pi-subagents' `subagent` tool, pi-loop's `/loop`, pi-jobs' wakes, and Pi's own paths.
- Adds the `pstack-models.md` model sheet and a pointer to `pi-tools.md` to the system prompt at every agent start.
- `scripts/sync.ts` builds the package from a pinned upstream commit when it is packed, and a scheduled workflow opens a pull request that moves the pin for each new upstream commit.
