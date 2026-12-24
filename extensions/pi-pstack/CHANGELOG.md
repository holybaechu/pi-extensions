# Changelog

## [0.5.0]

- Adds the `pstack.potetoMode` setting. `true` starts every session but a subagent's with poteto-mode on; the default is `false`. `/poteto-mode` and `/poteto-mode off` override it for one session, including after `/reload` and resume.
- While poteto-mode is on, the system prompt tells the agent to read the skill if it has not read it yet, as well as after compaction.
- `pi-tools.md` describes `potetoMode` in place of the `routing` setting that 0.4.0 removed.

## [0.4.0]

- `/poteto-mode` turns poteto-mode on for the session, and `/poteto-mode off` turns it off. While it is on, the system prompt points to the skill on every request, so its rules outlast compaction. `/skill:poteto-mode` turns it on too.
- Removes the `pstack.routing` setting and the routing instruction every session got. A session follows `poteto-mode` only once you turn the mode on, and only then gets the review note before a ship step. A leftover `routing` key gets the unknown-setting warning.

## [0.3.0]

- The routing instruction says to read `poteto-mode` in full and follow every step of its playbook, including `deslop` before commit and the `no-comments` review before review or ship.
- The first `git commit`, `git push`, `gh pr create`, `gh pr merge`, `npm publish` or `pnpm publish` in a session that loaded none of `deslop`, `no-comments` and `interrogate` gets a one-time note in its `bash` result to run them. It never blocks, and skips subagents and sessions with routing off.

## [0.2.2]

- Its peer dependency on Pi is `>=1.2.0`, the oldest Pi its tests pass on, rather than any version. npm warns when you install it into an older Pi.

## [0.2.1]

- A wrong `pstack.routing` setting's warning names the value pi-pstack uses, `true`, rather than saying pi-pstack ignores it. pi-pstack reads its settings with `@holybaechu/pi-settings`.

## [0.2.0]

- Reads the model sheet from the `pstack` key of Pi's `settings.json` (`defaults`, `budget`, `models`), not `pstack-models.md`, and warns when that file still exists. A project's `.pi/settings.json` can override it.
- Adds an instruction to every session but a subagent's to load `poteto-mode` for larger tasks, as pstack's session-start hook does elsewhere. `"pstack": { "routing": false }` turns it off.

## [0.1.0]

First release, built from pstack 0.15.51 ([cursor/plugins@aa9d1df](https://github.com/cursor/plugins/tree/aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb/pstack)).

- Ships pstack's skills, each as a `/<skill>` command, with `deslop`, `control-cli` and `control-ui` from Cursor's `cursor-team-kit`, and pstack's `poteto-agent` and `comment-sicko` agents. pi-subagents runs the agents.
- Rewrites a `subagent` call's Cursor model slug to a Pi model id and effort, and runs a `generalPurpose` call as pi-subagents' `delegate`.
- `skills/poteto-mode/references/pi-tools.md` maps the Cursor tools, model slugs and paths that pstack names to pi-subagents' `subagent` tool, pi-loop's `/loop`, pi-jobs' wakes, and Pi's own paths.
- Patches `worktree-audit.sh` to read Pi's sessions, so the worktree-cleanup playbook sees which worktrees Pi chats still use.
- Adds the `pstack-models.md` model sheet and a pointer to `pi-tools.md` to the system prompt at every agent start.
- `scripts/sync.ts` builds the package from a pinned upstream commit when it is packed, and a scheduled workflow opens a pull request that moves the pin for each new upstream commit.
