# Pi tool mapping for pstack

pstack's skills are written for Cursor. On Pi, pi-subagents runs subagents, pi-loop runs `/loop`, and a wake extension such as pi-jobs wakes the session. This file lists the Pi equivalent of each Cursor tool, model slug, path, and product feature that pstack names. Anything it does not list works as written.

Every skill is also a `/<skill>` command, as in Cursor. Skills point at each other by path, `../<name>/SKILL.md` from any skill's folder.

## Subagents (the `Task` tool)

Use pi-subagents' `subagent` tool. If the session has only `subagents_enable`, call it first.

| `Task` | `subagent` |
|---|---|
| `prompt`, `description` | `task`, `label` |
| `subagent_type: "poteto-agent"` or `"comment-sicko"` | the same `agent` name |
| `subagent_type: generalPurpose` | `agent: "delegate"`. It has no skills catalog by default, so name any skill it needs by absolute path in the task. |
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

## Model slugs

A Cursor slug such as `claude-opus-5-5-xhigh-fast` is a model id, an effort, and an optional `-fast` tier, which Pi does not have. Pass `model: "<id>:<effort>"`, as in `claude-opus-5-5:xhigh`. A bare id resolves only when one provider has it; otherwise pass `provider/id:effort`. `subagent({ action: "models" })` lists the ids this machine can use.

## Model sheet

`~/.cursor/rules/pstack-models.mdc` is `pstack-models.md` in the Pi agent directory (`~/.pi/agent`, or `$PI_CODING_AGENT_DIR`), without the Cursor rule frontmatter. pi-pstack adds it to the system prompt before every turn. Another pstack port may have written lines such as `opus @high` there: `<alias> @<level>` means `<model>:<level>`, `opus` is `claude-opus-5-5`, and `fable` is `claude-fable-5-2`. When `setup-pstack` rewrites the file, keep lines it does not own or ask the user.

## Cursor features

| In pstack | On Pi |
|---|---|
| `AskQuestion` | An `ask_user_question` tool if the session has one, otherwise a plain-text question that ends the turn |
| Cursor's `/loop` | pi-loop's `/loop` and its `loop` skill |
| The todo list | A `todo.md` checklist in the work directory |
| `/deslop` (cursor-team-kit) | Remove from the diff the comments, defensive checks, casts, and off-style code a human would not write. |
| `control-cli`, `control-ui` (cursor-team-kit) | Run the CLI with `bash` and read its output. Drive a UI with whatever automation you have, or hand the user a concrete manual check. |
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

`worktree-audit.sh` reads Cursor transcripts only, so on Pi it never finds a worktree's last chat and can call a worktree in use safe. Before pruning, search `~/.pi/agent/sessions/` for each worktree path and treat a session from the last 4 days as `verify-recent-chat`. Ask the user for pinned chats, and skip the Cursor app-support cleanup.
