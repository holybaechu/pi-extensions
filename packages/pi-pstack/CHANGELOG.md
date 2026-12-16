# Changelog

## [0.1.0]

First release, built from pstack 0.15.51 ([cursor/plugins@aa9d1df](https://github.com/cursor/plugins/tree/aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb/pstack)).

- Ships pstack's skills, each as a `/<skill>` command, with `deslop`, `control-cli` and `control-ui` from Cursor's `cursor-team-kit`, and pstack's `poteto-agent` and `comment-sicko` agents. pi-subagents runs the agents.
- Rewrites a `subagent` call's Cursor model slug to a Pi model id and effort, and runs a `generalPurpose` call as pi-subagents' `delegate`.
- `skills/poteto-mode/references/pi-tools.md` maps the Cursor tools, model slugs and paths that pstack names to pi-subagents' `subagent` tool, pi-loop's `/loop`, pi-jobs' wakes, and Pi's own paths.
- Patches `worktree-audit.sh` to read Pi's sessions, so the worktree-cleanup playbook sees which worktrees Pi chats still use.
- Adds the `pstack-models.md` model sheet and a pointer to `pi-tools.md` to the system prompt at every agent start.
- `scripts/sync.ts` builds the package from a pinned upstream commit when it is packed, and a scheduled workflow opens a pull request that moves the pin for each new upstream commit.
