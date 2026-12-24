# Pi tool mapping for pstack

pstack's skills are written for Cursor. On Pi, pi-subagents runs subagents, pi-loop runs `/loop`, and a wake extension such as pi-jobs wakes the session. This file lists the Pi equivalent of each Cursor tool, path, and product feature that pstack names. Anything it does not list works as written.

Every skill is also a `/<skill>` command, as in Cursor. Skills point at each other by path, `../<name>/SKILL.md` from any skill's folder.

## Subagents (the `Task` tool)

Use pi-subagents' `subagent` tool. If the session has only `subagents_enable`, call it first.

| `Task` | `subagent` |
|---|---|
| `prompt`, `description` | `task`, `label` |
| `subagent_type` | `agent`, with the same name. pi-pstack runs `generalPurpose` as pi-subagents' `delegate`, which has no skills catalog by default, so name any skill it needs by absolute path in the task. |
| `model` | `model`, with the same Cursor slug. pi-pstack turns `claude-opus-5-5-xhigh-fast` into `claude-opus-5-5:xhigh`. When pi-subagents says an id is ambiguous, add its provider, as in `anthropic/claude-opus-5-5-xhigh-fast`. |
| `run_in_background: true` | `async: true` |
| `run_in_background: false`, or none | `async: false`. pi-subagents defaults to background, so always pass `async`. |
| `readonly: true` | Say in the task that the child must not change any file. |
| `environment: "cloud"` | No cloud agents on Pi. Run locally, with `worktree: true` when the child writes. |
| `cloud_base_branch: <b>` | `worktree: true, options: { baseRef: "origin/<b>" }` |
| `resume` | `subagent({ action: "resume", id, message })`, or `action: "steer"` while it runs |
| `Await`, a Project worker | A background child reports back on its own; do not poll. A Project worker is a background child with `worktree: true`. |

- A child that writes in parallel with others needs `worktree: true`, which pi-subagents refuses on a checkout with uncommitted changes. When the child must see those changes, as in `arena` and `interrogate`, make the worktree yourself: `git worktree add --detach <dir> HEAD`, `git diff HEAD --binary | git -C <dir> apply`, copy the untracked files, and pass `cwd: <dir>` instead of `worktree`.
- pi-subagents stops a child after 30 minutes unless `options: { timeoutMs }` is longer. `poteto-agent` allows 4 hours. Give a long `delegate` child its own `timeoutMs`.
- A foreground child (`async: false`) loads no extensions, so it has no MCP tools, no wake tools, and no pointer to this file.
- A child cannot wait on CI or loop. It opens its PR and reports. The parent's `/loop` runs the babysit playbook for each PR and starts a fresh child for each fix round.

## Model sheet

`~/.cursor/rules/pstack-models.mdc` is the `pstack` key of Pi's `settings.json`: the global one in the Pi agent directory (`~/.pi/agent`, or `$PI_CODING_AGENT_DIR`), or a project's `.pi/settings.json`, whose keys win. pi-pstack shows it in the system prompt as the rule's lines, so read the rule there. When `setup-pstack` writes the rule, it edits that key and leaves every other key of the file as it is:

```json
"pstack": {
  "defaults": 3,
  "budget": "large (xhigh)",
  "models": {
    "feature, refactoring": "claude-opus-5-5-xhigh-fast",
    "arena runners": ["claude-fable-5-2-high", "claude-opus-5-5-high-fast", "gemini-4-neon-xhigh"]
  }
}
```

`models` has one entry per role line, a list for a panel role. `potetoMode: true` starts every session but a subagent's with poteto-mode on; `/poteto-mode` and `/poteto-mode off` override it for one session. `setup-pstack` does not own that entry. Keep entries `setup-pstack` does not own, or ask the user. To list the models this machine can use, call `subagent({ action: "models" })`; Cursor slugs for them work as values, as do Pi ids such as `claude-opus-5-5:high`. Settings apply to sessions started after the edit, or after `/reload`.

## Cursor features

| In pstack | On Pi |
|---|---|
| `AskQuestion` | An `ask_user_question` tool if the session has one, otherwise a plain-text question that ends the turn |
| Cursor's `/loop` | pi-loop's `/loop` and its `loop` skill |
| The todo list | A `todo.md` checklist in the work directory |
| Cursor's `create-skill` | Pi's `docs/skills.md`. Write the skill to `.pi/skills/<name>/` or to `skills/<name>/` in the Pi agent directory. |
| The run's PR tool | `gh pr create`, not as a draft |
| Custom Modes, Plan Mode, `/add-plugin` | None on Pi. Start each task with `/poteto-mode`. Install with `pi install npm:@holybaechu/pi-pstack`, plus `npm:pi-subagents` and `npm:@holybaechu/pi-loop`. |
| `docs/harness/` | Other harnesses. This file is the Pi mapping. |

## Paths

| In pstack | On Pi |
|---|---|
| `~/.cursor/projects/<slug>/agent-transcripts/` | `~/.pi/agent/sessions/--<cwd>--/`, with `<cwd>` the working directory minus its leading `/` and each `/` as `-`. Each line is an entry with `id` and `parentId`; a message is `type: "message"` with `message.role`. Follow `parentId` back from the last entry for the active branch. |
| `.cursor/skills/`, `~/.cursor/skills/` | `.pi/skills/`, and `skills/` in the Pi agent directory |
| `.cursor/rules/`, `~/.cursor/rules/` | `AGENTS.md` in the project, or in the Pi agent directory |
| `~/.cursor/plugins/`, `.cursor-plugin/plugin.json` | pi-pstack's installed directory (`pi list`) and its `package.json`. Never edit it; a same-named skill in `.pi/skills/` replaces the package's copy. |

In the worktree-cleanup playbook, `worktree-audit.sh` reads Pi's sessions as well as Cursor's transcripts. Pi has no sidebar of pinned chats, so ask the user which sessions are still in use, and skip the Cursor app-support cleanup.
