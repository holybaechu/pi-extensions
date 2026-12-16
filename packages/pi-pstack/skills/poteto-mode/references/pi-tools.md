# Pi tool mapping for pstack

pstack skills are written in Claude Code tool language: the `Skill` tool, the `Agent` tool, `AskUserQuestion`, `ScheduleWakeup`, and Claude model names. This file maps each to Pi as the `@holybaechu/pi-pstack` package sets it up. That package ships the skills and agents and runs subagents through [pi-subagents](https://www.npmjs.com/package/pi-subagents), `/loop` through [pi-loop](https://www.npmjs.com/package/@holybaechu/pi-loop), and wakes through [pi-jobs](https://www.npmjs.com/package/@holybaechu/pi-jobs). Read this when a pstack skill names a Claude tool, a driver or bundled skill, or a Claude model.

## Tool actions

| pstack / Claude action | Pi equivalent |
|---|---|
| Read, create, or edit a file | `read`, `write`, `edit` (exact text replacement) |
| Delete a file, run a command | `bash` |
| Search file contents, find files | `grep`, `find` and `ls` when enabled, otherwise `bash` with `rg`, `grep`, `find`, `ls` |
| Fetch a URL | `bash` with `curl` |
| Search the web | Pi has none built in. Use an MCP server or extension that provides one. |
| Invoke a skill (the `Skill` tool, `/command`) | Skills load natively. Read a skill's `SKILL.md` when its description matches; the user forces one with `/skill:<name>`. |
| Dispatch a subagent (the `Agent` or `Task` tool) | `subagent({ agent, task, label, model, async })`. See Subagents below. |
| Dispatch N parallel subagents in one turn | N `subagent` calls with `async: true` in one response, or one workflow with `runs.all` (pi-subagents' `docs/tool-reference.md`) |
| Wait for a background subagent | Do not poll. Its completion arrives on its own as a `subagent-notify` message that ends with what to do next. |
| Continue or steer a subagent (`SendMessage`) | Running: `subagent({ action: "steer", id, message })`. Finished: `subagent({ action: "resume", id, message })`. |
| List subagents | `subagent({ action: "status" })`. Add `id` for one run, and `options: { view: "transcript" }` for its transcript. |
| Stop a subagent | `subagent({ action: "stop", id })` for a background run, `subagent({ action: "interrupt", id })` to pause one |
| Track tasks (`TaskCreate`, `TaskUpdate`, `TodoWrite`) | Pi has no task tool. Keep the `todo.md` checklist poteto-mode describes for that case. |
| Ask the human a fixed-choice question (`AskUserQuestion`) | Use an `ask_user_question` tool when the session has one. Otherwise ask in plain text and end your turn. |
| Schedule a self-paced re-invocation (`ScheduleWakeup`) | A one-shot wake: pi-jobs' `schedule_wake` with `delay`, or whatever one-shot wake tool the session has. See Loops and wakes. |
| The `loop` skill, `/loop` | pi-loop's `/loop [interval] <prompt>` and its `loop` skill. See Loops and wakes. |
| Read this workspace's session transcripts | Pi sessions live in `~/.pi/agent/sessions/--<cwd>--/` (under `$PI_CODING_AGENT_DIR` when set), where `<cwd>` is the working directory without its leading `/` and with each `/` as `-`. Each file opens with a `session` header; every later line is an entry with an `id` and a `parentId`, and a message entry is `type: "message"` with `message.role` `user`, `assistant`, or `toolResult`. Abandoned branches stay in the file, so follow `parentId` back from the last entry. A subagent's session header names the parent session file as `parentSession`, and `subagent({ action: "status", id })` prints its path. Read only this workspace's directory, never a glob across `sessions/`. |

## Subagents

pi-subagents provides the `subagent` tool. In a fresh session it may expose only `subagents_enable`. When a pstack skill or the user calls for a subagent, call `subagents_enable({})` first, and `subagent` is available on the next request.

Map each `Agent` call field like this:

| `Agent` field | `subagent` field |
|---|---|
| `prompt` | `task` |
| `description` | `label` |
| `subagent_type` | `agent`. `pstack:poteto-agent`, `pstack:comment-sicko`, `pstack:thermo-nuclear-review-subagent`, and `pstack:thermo-nuclear-code-quality-review-subagent` keep their names; they are aliases of this package's agents. `general-purpose` becomes `delegate`, pi-subagents' general child. Claude Code's built-in types such as `Explore` and `Plan` do not exist; use `delegate` and put the constraint in the task. pi-subagents' other agents (`scout`, `worker`, `reviewer`, `oracle`) are also available. |
| `model` | `model`, as a Pi model id. Look the alias up in Model names below. |
| `effort` | a `:<level>` suffix on `model`, as in `anthropic/claude-opus-5-5:high`. Levels are `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`. |
| `run_in_background: true` | `async: true` |
| `run_in_background: false`, or no `run_in_background` | `async: false`, which blocks until the child finishes and returns its output. pi-subagents runs a call without `async` in the background, unlike Claude Code, so always pass it. |
| `isolation: "worktree"` | `worktree: true`. pi-subagents makes a managed git worktree and refuses when the checkout has uncommitted changes, so commit first or run without it. |
| `readonly: true` | Say in the task that the child must not change any file. |

The rest of the policy is unchanged. Pass file pointers, not inlined context. Give each writing worker its own worktree or output directory. Review every subagent's diff yourself.

How the children differ from Claude Code's:

- A `pstack:` agent keeps Pi's base prompt, the project's instruction files, the global `AGENTS.md`, and the skills catalog. `delegate` keeps the base prompt and the project's instruction files, but by default it has no skills catalog and only the tools `read`, `grep`, `find`, `ls`, `bash`, `edit`, and `write`. When a `delegate` task needs a pstack skill, name the skill's `SKILL.md` by absolute path in the task. The user can widen `delegate` with `subagents.agentOverrides` in Pi's settings.
- A background child loads the parent's installed extensions, pi-pstack included, so it gets the model sheet and the pointer to this file. It does not get the poteto-mode mandate, as a Claude Code subagent runs no `SessionStart` hook. A foreground child (`async: false`) loads no extensions.
- A child can start its own subagents only when its agent allows nesting (`allowNestedSubagents`). The `pstack:` agents do not, so a child that needs a fan-out reports back and the parent runs it.
- An unknown agent fails and suggests the closest name. `subagent({ action: "list" })` lists agents, at most 30; add `options: { search }` to narrow it.
- `subagent({ action: "doctor" })` checks pi-subagents' setup when a launch fails. Report the failure instead of silently switching to another way of running the work.

## Model names

Skills name models by the Claude aliases in their Models sections, and `pstack-models.md` may too. Pass `model` the Pi id for the alias, from the column of the provider the session's current model comes from. Other providers use the `anthropic` column.

| Alias | `anthropic` | `openai` | `openai-codex` | `minimax` | `minimax-cn` |
| --- | --- | --- | --- | --- | --- |
| `opus` | `anthropic/claude-opus-5-5` | `openai/gpt-6.1-sol` | `openai-codex/gpt-6.1-sol` | `minimax/MiniMax-M3` | `minimax-cn/MiniMax-M3` |
| `fable` | `anthropic/claude-fable-5-2` | `openai/gpt-6-astra` | `openai-codex/gpt-6-astra` | `minimax/MiniMax-M3` | `minimax-cn/MiniMax-M3` |
| `sonnet` | `anthropic/claude-sonnet-5-5` | `openai/gpt-6.1-sol` | `openai-codex/gpt-6.1-sol` | `minimax/MiniMax-M3.1-Flash` | `minimax-cn/MiniMax-M3.1-Flash` |
| `haiku` | `anthropic/claude-haiku-5-5` | `openai/gpt-6-luna` | `openai-codex/gpt-6-luna` | `minimax/MiniMax-M3.1-Flash` | `minimax-cn/MiniMax-M3.1-Flash` |

A `pi models: opus=<provider/id>, sonnet=<provider/id>` line in the override sheet points each alias it names at another Pi model, whatever the session's provider. A full `provider/id` in a skill or the sheet passes through unchanged. `inherit-parent`, `auto`, or no model means: omit `model`, and the child runs on pi-subagents' default model for the agent (by default the parent's).

Diverse-model panels (`arena`, `interrogate`) stay diverse only while their aliases resolve to distinct models. If one model family is all you can reach, vary the effort instead and say in the verdict that diversity was reduced.

Pi bills Claude used through Pi per token, as extra usage, even on a Claude subscription, and each multi-model panel multiplies that cost.

## Loops and wakes

pi-loop provides `/loop [interval] <prompt>` and the `loop` skill. Where a pstack skill (`babysit`, the Babysit and Autopilot playbooks) says to use the loop skill or arm a `/loop`, read pi-loop's `loop` skill and follow it. It arms the loop through whatever wake mechanism the session has, such as pi-jobs' `schedule_wake` (a delayed or recurring prompt) and `start_job` (a background command that wakes you on output or exit). Each wake starts a turn only while Pi is idle and open, so a `pi -p` run and a subagent cannot loop.

Where a skill says `ScheduleWakeup` with a delay and a prompt, arm one one-shot wake with that delay and prompt, such as `schedule_wake({ delay: "5m", prompt })`. To cancel, use that tool's cancel, such as pi-jobs' `cancel_job`. Never fake a wake with a foreground `sleep`.

## Session routing

The pi-pstack extension adds four system prompt sections at every agent start, so compaction cannot drop them:

- `pstack-session-start`: the poteto-mode mandate that Claude Code's `SessionStart` hook injects, with each `pstack:<skill>` written by its bare skill name. A subagent does not get it, and neither does a session whose sheet has `session hook: off`.
- `pstack-models`: the override sheet. That is `pstack-models.md` in the Pi agent directory (`$PI_CODING_AGENT_DIR` when set, otherwise `~/.pi/agent`). A sheet committed at `.claude/pstack-models.md` at the repository root replaces it in that project.
- `pstack-pi-tools`: a pointer to this file.
- `pstack-parallel-calls`: Claude Code's sentence on making independent tool calls in one response.

A skill whose frontmatter lists `paths:` globs, such as `typescript-best-practices`, is loaded on Claude Code when a matching file is touched. On Pi, the first `read`, `edit`, or `write` of a matching file appends a note to that tool result naming the skill to load.

## Driver and bundled skills pstack references

| Skill or driver named in pstack | On Pi |
|---|---|
| `run` (drive a CLI, TUI, or server to see a change work) | Pi has no `run` skill. Run the app yourself with `bash` and observe the real output. |
| `verify` (the project's `.claude/skills/verify/`, or Claude Code's `/verify`) | Pi does not discover `.claude/skills/`. Read the project skill's `SKILL.md` by path, or add `../.claude/skills` to `skills` in `.pi/settings.json`. Without one, drive the app as for `run`. |
| Project UI driver | Drive the UI with whatever automation you have, or hand the user a concrete manual check. Do not claim done without observing the artifact. |
| `plugin-dev:skill-development` | Follow Pi's skills documentation and the Agent Skills specification: `name` and `description` frontmatter, a directory named after the skill, and progressive disclosure. |
| `loop` | pi-loop's `loop` skill (see Loops and wakes) |

## Per-skill notes

| Skill | On Pi |
|---|---|
| `poteto-mode` | The todolist falls back to `todo.md`. The worker kickoff line still names `worker.md` by absolute path. The Eval and Session pickup playbooks read transcripts from the Pi sessions directory. |
| `setup-pstack` | The sheet is `pstack-models.md` in the Pi agent directory, or a project's `.claude/pstack-models.md`, and pi-pstack loads it, so no include line is needed. List models with `pi --list-models`. For a family whose model is not listed, offer a `pi models:` line. The `session hook` line applies; `off` stops pi-pstack adding the mandate. The `pi agent tools`, `pi ask tool`, and `pi agent host` lines are for upstream pstack's own Pi extension and do nothing here. |
| `interrogate`, `arena`, `swarm`, `teach`, `why`, `maintain-verification-skill` | Each parallel subagent is a background `subagent` call, mapped as in Subagents. Keep panels on distinct models. |
| `how` | Its read-only subagent is `delegate`, with the task saying it must not change files. |
| `no-comments` | Run `pstack:comment-sicko` without `worktree: true`, because a worktree starts from `HEAD` and lacks the uncommitted changes. Pass it the scope, not a request to run `/no-comments`. |
| `babysit` | `loop` and `AskUserQuestion` map as above. |
| `recall`, `reflect`, `show-me-your-work`, `automate-me` | Read transcripts from the Pi sessions directory (see Tool actions), not `~/.claude/projects/`. Pi does not discover `.claude/skills/`, so write or copy a skill to `.pi/skills/<name>/` for a project or to the Pi agent directory's `skills/<name>/` for every project. Never edit pi-pstack's installed files; a skill of the same name in those folders replaces the package's copy. |
| `create-verification-skill`, `maintain-verification-skill`, `create-formal-verification-skill`, `maintain-formal-verification-skill` | Write project skills where Pi discovers them, `.pi/skills/<name>/` or `.agents/skills/<name>/`, not `.claude/skills/`. |

## Vendored scripts

`skills/poteto-mode/scripts/` ships the `watch-pr` PR watcher and `worktree-audit.mjs`. Run them through `bash`; they need `bun` and `gh`. `worktree-audit.mjs` reads Pi's `sessions/` directory under `$PI_CODING_AGENT_DIR` (default `~/.pi/agent`) along with Claude Code's and Codex's.

## Instructions file

Where a pstack skill says "your instructions file", on Pi that is `AGENTS.md` or `CLAUDE.md`, which Pi loads from the working directory and each parent directory, plus `AGENTS.md` in the Pi agent directory.
