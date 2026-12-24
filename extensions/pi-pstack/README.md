<h1 align="center">pi-pstack</h1>

<p align="center">Use Cursor's pstack workflows in Pi for code walkthroughs, implementation and review.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-pstack"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-pstack"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-pstack/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.2.0 or later" src="https://img.shields.io/badge/pi-1.2.0%2B-6f42c1"></a>
</p>

[pstack](https://github.com/cursor/plugins/tree/main/pstack) is Lauren Tan's collection of skills and agents for Cursor. You can run an individual skill in Pi or let `/poteto-mode` choose a playbook for each task.

## Install

The commands below use [pi-subagents](https://www.npmjs.com/package/pi-subagents) to run agents and [pi-loop](https://www.npmjs.com/package/@holybaechu/pi-loop) to repeat tasks. [pi-jobs](https://www.npmjs.com/package/@holybaechu/pi-jobs) starts each new turn and requires Pi 1.8.0 or later. Skip pi-jobs if you already have a compatible scheduler.

```sh
pi install npm:pi-subagents
pi install npm:@holybaechu/pi-loop
pi install npm:@holybaechu/pi-jobs
pi install npm:@holybaechu/pi-pstack
```

Pi warns at startup if pi-subagents or pi-loop is missing.

## Try a walkthrough

Open Pi in a repository and ask about a specific code path:

```text
/how Trace a request from the HTTP router to the database. Where is access checked?
```

| Command | Purpose |
|---|---|
| `/setup-pstack` | Choose models and reasoning budgets before running multiple agents. |
| `/interrogate Review my staged changes` | Have reviewers challenge a change and reproduce their findings. |
| `/arena Design a parser for this format` | Run several approaches in parallel and combine the best parts. |
| `/poteto-mode Fix the flaky login test` | Start a task and keep playbook selection on for future requests. |
| `/poteto-mode off` | Return to explicit skill commands. |

**Poteto mode is opt-in.** It survives `/reload`, compaction and session resume. Subagents don't inherit it. `/skill:poteto-mode` also turns it on. To start sessions with it on, set [`pstack.potetoMode`](#settings).

## Settings

`/setup-pstack` writes the `pstack` key in `~/.pi/agent/settings.json`. A project's `.pi/settings.json` can override it. Pi includes these choices in the system prompt.

To start sessions with poteto mode on, add `potetoMode` to that key. It is `false` by default.

```json
{
	"pstack": {
		"potetoMode": true
	}
}
```

`/poteto-mode` and `/poteto-mode off` override the setting for one session, including after `/reload` and resume. Subagents never start in poteto mode.

Pi asks multiple-choice questions in plain text by default. For a dialog, run `pi install npm:@juicesharp/rpiv-ask-user-question` unless you already have an `ask_user_question` tool. Pi refuses to start with duplicate tools.

## How Pi runs pstack

Invoke skills as `/<name>` or `/skill:<name>`. Pi includes all upstream pstack skills except `make-bot-ui`. It also includes `deslop`, `control-cli`, and `control-ui` from `cursor-team-kit`.

The [Pi tool map](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-pstack/overlay/skills/poteto-mode/references/pi-tools.md) translates Cursor instructions. For example, `Task` becomes `subagent`, and `claude-opus-5-5-xhigh-fast` becomes `claude-opus-5-5:xhigh`. Known Pi model IDs stay unchanged. Pi runs `poteto-agent` with a four-hour timeout and also includes `comment-sicko`. Cursor's `generalPurpose` maps to `delegate`.

In poteto mode, Pi checks whether the agent has loaded `deslop`, `no-comments`, or `interrogate`. If not, the first commit, push, pull request, merge, or publish command in bash returns a review reminder. The reminder never blocks the command.

The first `read`, `edit`, or `write` on a `.ts` or `.tsx` file prompts the agent to load `typescript-best-practices`.

## Settings for delegate

By default, `delegate` has a fixed tool list, no skills catalog and no global `AGENTS.md`. Pass a skill's path in the task if the child needs it. To inherit the parent's skills, tools and global instructions instead, add this to `~/.pi/agent/settings.json`:

```json
{
	"subagents": {
		"agentOverrides": {
			"delegate": {
				"inheritSkills": true,
				"inheritGlobalContext": true,
				"tools": "inherit"
			}
		}
	}
}
```

The override applies wherever `delegate` runs, including pi-subagents' own workflows.

[Sync pi-pstack with Cursor](https://github.com/holybaechu/pi-extensions/blob/main/CONTRIBUTING.md#sync-pi-pstack-with-cursor)

## License

GPL-3.0-only for this package's own code and files. The skills, agents and docs come from pstack under the MIT license; see `vendor/LICENSE` in the published package.
