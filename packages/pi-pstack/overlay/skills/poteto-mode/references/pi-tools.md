# Pi tool mapping for pstack

pstack's skills are written for Cursor: the `Task` tool, `AskQuestion`, Cursor model slugs, `~/.cursor/` paths, and Cursor's `/loop`. This file maps each to Pi as the `@holybaechu/pi-pstack` package sets it up. That package ships the skills and agents and runs subagents through [pi-subagents](https://www.npmjs.com/package/pi-subagents), `/loop` through [pi-loop](https://www.npmjs.com/package/@holybaechu/pi-loop), and wakes through [pi-jobs](https://www.npmjs.com/package/@holybaechu/pi-jobs). Read this when a pstack skill names a Cursor tool, model, path, or plugin.

## Skills

Every pstack skill except `setup-pstack` hides from the model and loads only when invoked, as in Cursor. pi-pstack registers `/<skill>` for each one, so `/poteto-mode`, `/how` and `/no-comments` work as the skills write them. `/skill:<name>` works too. Skills point at each other by path, `../<name>/SKILL.md` from any skill's folder, so read a skill by path when another skill routes to it.

## Tool actions

| Cursor action | Pi equivalent |
|---|---|
| Read, create, or edit a file | `read`, `write`, `edit` (exact text replacement) |
| Delete a file, run a command | `bash` |
| Search file contents, find files | `grep`, `find` and `ls` when enabled, otherwise `bash` with `rg`, `grep`, `find`, `ls` |
| Fetch a URL | `bash` with `curl` |
| Search the web | Pi has none built in. Use an MCP server or extension that provides one. |
| Start a subagent (the `Task` tool) | `subagent({ agent, task, label, model, async })`. See Subagents. |
| Start N parallel subagents in one message | N `subagent` calls with `async: true` in one response |
| Wait for a background subagent (`Await`) | Do not poll. Its completion arrives on its own as a `subagent-notify` message that ends with what to do next. |
| Resume a subagent (`resume`) | Running: `subagent({ action: "steer", id, message })`. Finished: `subagent({ action: "resume", id, message })`. |
| List or stop subagents | `subagent({ action: "status" })`; `subagent({ action: "stop", id })` |
| A Project worker | A background subagent with `worktree: true` |
| The todo list | Pi has no task tool. Keep the `todo.md` checklist in the work directory, with the playbook steps verbatim and each `skip: <reason>` line. |
| Ask the human a fixed-choice question (`AskQuestion`) | Use an `ask_user_question` tool when the session has one. Otherwise ask in plain text and end your turn. |
| Cursor's built-in `/loop` | pi-loop's `/loop [interval] <prompt>` and its `loop` skill. See Loops and wakes. |
| Read this workspace's transcripts (`~/.cursor/projects/<slug>/agent-transcripts/`) | Pi sessions live in `~/.pi/agent/sessions/--<cwd>--/` (under `$PI_CODING_AGENT_DIR` when set), where `<cwd>` is the working directory without its leading `/` and with each `/` as `-`. Each file opens with a `session` header; every later line is an entry with an `id` and a `parentId`, and a message entry is `type: "message"` with `message.role` `user`, `assistant`, or `toolResult`. Abandoned branches stay in the file, so follow `parentId` back from the last entry. A subagent's session header names its parent session file as `parentSession`. Read only this workspace's directory, never a glob across `sessions/`. |

## Subagents

pi-subagents provides the `subagent` tool. In a fresh session it may expose only `subagents_enable`. When a pstack skill or the user calls for a subagent, call `subagents_enable({})` first, and `subagent` is available on the next request.

| `Task` field | `subagent` field |
|---|---|
| `prompt` | `task` |
| `description` | `label` |
| `subagent_type` | `agent`. `poteto-agent` and `comment-sicko` keep their names; they are this package's agents. `generalPurpose` becomes `delegate`, pi-subagents' general child. pi-subagents' other agents (`scout`, `worker`, `reviewer`, `oracle`) are also available. |
| `model` | `model`, translated as in Model names |
| `run_in_background: true` | `async: true` |
| `run_in_background: false`, or none | `async: false`, which blocks until the child finishes. pi-subagents runs a call without `async` in the background, so always pass it. |
| `readonly: true` | Say in the task that the child must not change any file. |
| `environment: "cloud"` | Pi has no cloud agents. Run the child locally, with `worktree: true` when it writes. |
| A worktree | `worktree: true`. pi-subagents makes a managed git worktree and refuses when the checkout has uncommitted changes, so commit first or run without it. |

The rest of the policy is unchanged. Pass file pointers, not inlined context. Give each writing worker its own worktree or output directory. Review every subagent's diff yourself.

How the children behave:

- `poteto-agent` and `comment-sicko` keep Pi's base prompt, the project's instruction files, the global `AGENTS.md`, and the skills catalog. `poteto-agent` runs in the background on `claude-opus-5-5` at `xhigh` unless the call sets `model`.
- `delegate` keeps the base prompt and the project's instruction files, but by default it has no skills catalog and only the tools `read`, `grep`, `find`, `ls`, `bash`, `edit`, and `write`. When a `delegate` task needs a pstack skill, name the skill's `SKILL.md` by absolute path in the task. The user can widen `delegate` with `subagents.agentOverrides` in Pi's settings.
- A background child loads the parent's installed extensions, pi-pstack included, so it gets the model sheet and the pointer to this file. A foreground child (`async: false`) loads no extensions.
- A child can start its own subagents only when its agent allows nesting. pstack's agents do not, so a child that needs a fan-out reports back and the parent runs it.
- An unknown agent fails and suggests the closest name. `subagent({ action: "doctor" })` checks pi-subagents' setup when a launch fails. Report the failure instead of silently running the work another way.

## Model names

pstack names Cursor model slugs such as `claude-opus-5-5-xhigh-fast` or `gemini-4-neon-high`. A slug is a model id, then an effort, then an optional `-fast` tier. Pass the model id with the effort as a `:<level>` suffix, and drop `-fast`, which Pi does not have: `claude-opus-5-5-xhigh-fast` becomes `model: "claude-opus-5-5:xhigh"`. pi-subagents resolves a bare id against Pi's model registry, preferring the session's provider. When the id exists under more than one provider, add the provider, as in `anthropic/claude-opus-5-5:xhigh`. `pi --list-models` lists what this machine can reach. When a model is not available, fall back as the skill says, and say so.

## Model sheet

`~/.cursor/rules/pstack-models.mdc` is `pstack-models.md` in the Pi agent directory (`$PI_CODING_AGENT_DIR` when set, otherwise `~/.pi/agent`). pi-pstack adds it to the system prompt as the `pstack-models` section, so read the roles from there. `setup-pstack` writes that file, with the same content and no Cursor rule frontmatter. Its role values may be Cursor slugs or Pi model ids; translate a slug as in Model names.

## Loops and wakes

pi-loop provides `/loop [interval] <prompt>` and the `loop` skill. Where a pstack skill or playbook arms a `/loop`, read pi-loop's `loop` skill and follow it. It arms the loop through whatever wake mechanism the session has, such as pi-jobs' `schedule_wake` (a delayed or recurring prompt) and `start_job` (a background command that wakes you on output or exit). Each wake starts a turn only while Pi is idle and open, so a `pi -p` run and a subagent cannot loop. Never fake a wake with a foreground `sleep`.

## Cursor plugins and paths pstack references

| In pstack | On Pi |
|---|---|
| `/deslop`, `control-ui`, `control-cli` from the `cursor-team-kit` plugin | pi-pstack does not ship them. For `/deslop`, review the diff yourself for comments a human would not write, needless defensive checks, type casts, and style that differs from the file, and remove them. For `control-cli`, run the CLI with `bash` and observe the real output. For `control-ui`, drive the UI with whatever automation you have, or hand the user a concrete manual check. |
| Cursor's built-in skills, such as its babysit skill | Not on Pi. Use the pstack playbook the skill names. |
| `.cursor/skills/<name>/` | `.pi/skills/<name>/` in the project |
| `~/.cursor/skills/<name>/` | `skills/<name>/` in the Pi agent directory |
| `.cursor/rules/`, `~/.cursor/rules/` | `AGENTS.md` in the project, or in the Pi agent directory for every project |
| `~/.cursor/plugins/` | The pi-pstack package directory that `pi list` shows. Never edit it; a skill of the same name in `.pi/skills/` or the Pi agent directory's `skills/` replaces the package's copy. |
| `.cursor/worktrees/` | pi-subagents' managed worktrees |
| Bugbot | Cursor's review bot on GitHub. Its comments arrive on the pull request as from any other reviewer. |

A skill whose frontmatter lists `paths:` globs, such as `typescript-best-practices`, applies when a matching file is touched. On Pi, the first `read`, `edit`, or `write` of a matching file appends a note to that tool result naming the skill to load.

## Instructions file

Where a pstack skill says "your instructions file" or a Cursor rule, on Pi that is `AGENTS.md` or `CLAUDE.md`, which Pi loads from the working directory and each parent directory, plus `AGENTS.md` in the Pi agent directory.
