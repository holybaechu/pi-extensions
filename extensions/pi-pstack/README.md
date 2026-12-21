<h1 align="center">pi-pstack</h1>

<p align="center">Use Cursor's pstack workflows in Pi for code walkthroughs, implementation and review.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-pstack"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-pstack"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-pstack/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.2.0 or later" src="https://img.shields.io/badge/pi-1.2.0%2B-6f42c1"></a>
</p>

[pstack](https://github.com/cursor/plugins/tree/main/pstack) is Lauren Tan's collection of skills and agents for Cursor. You can run an individual skill in Pi or let `/poteto-mode` choose a playbook for each task.

## Install

```sh
pi install npm:pi-subagents
pi install npm:@holybaechu/pi-loop
pi install npm:@holybaechu/pi-jobs
pi install npm:@holybaechu/pi-pstack
```

[pi-subagents](https://www.npmjs.com/package/pi-subagents) runs the agents. Autonomous playbooks use [pi-loop](https://www.npmjs.com/package/@holybaechu/pi-loop) to repeat work and [pi-jobs](https://www.npmjs.com/package/@holybaechu/pi-jobs) to wake Pi between runs. The full setup above needs at least Pi 1.8.0 for pi-jobs. Skip pi-jobs if you already have a compatible scheduler. Pi warns at startup if pi-subagents or pi-loop is missing.

## Try a walkthrough

Open Pi in a repository and ask about a specific code path:

```text
/how Trace a request from the HTTP router to the database. Where is access checked?
```

| Command | Use it to… |
|---|---|
| `/setup-pstack` | Choose models and reasoning budgets before running multiple agents. |
| `/interrogate Review my staged changes` | Have reviewers challenge a change and reproduce their findings. |
| `/arena Design a parser for this format` | Run several approaches in parallel and combine the best parts. |
| `/poteto-mode Fix the flaky login test` | Start a task and keep playbook selection on for future requests. |
| `/poteto-mode off` | Return to explicit skill commands. |

**Poteto mode is opt-in.** It survives `/reload`, compaction and session resume. Subagents don't inherit it. `/skill:poteto-mode` also turns it on.

## Settings

`/setup-pstack` writes the `pstack` key in `~/.pi/agent/settings.json`. A project's `.pi/settings.json` can override it. Pi includes these choices in the system prompt.

For multiple-choice dialogs, optionally install `npm:@juicesharp/rpiv-ask-user-question` with `pi install`. Without it, questions appear as text. Don't install two providers of `ask_user_question`: Pi refuses to start with duplicate tools.

## What it adds

- **Skills:** All upstream pstack skills except `make-bot-ui`, plus `deslop`, `control-cli` and `control-ui` from `cursor-team-kit`. Invoke them as `/<name>` or `/skill:<name>`.
- **Agents:** `poteto-agent` (four-hour timeout) and `comment-sicko`. Cursor's `generalPurpose` maps to `delegate`.
- **Tool and model names:** The [Pi tool map](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-pstack/overlay/skills/poteto-mode/references/pi-tools.md) translates Cursor instructions. For example, `Task` becomes `subagent`, and `claude-opus-5-5-xhigh-fast` becomes `claude-opus-5-5:xhigh`. Known Pi model IDs stay unchanged.
- **Review reminders:** In poteto mode, the first commit, push, PR creation, merge or publish through bash gets a reminder if no `deslop`, `no-comments` or `interrogate` review skill has loaded. The reminder appears in the result and never blocks the command.
- **TypeScript:** The first `read`, `edit` or `write` on a `.ts` or `.tsx` file prompts the agent to load `typescript-best-practices`.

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

## Staying in sync with upstream

Run these commands from `extensions/pi-pstack`:

```bash
pnpm run sync                       # build from the pinned commit
pnpm run sync --latest              # pin the newest commit that touches those directories
pnpm run sync --commit <full sha>   # pin one commit
```

`upstream.json` pins a [cursor/plugins](https://github.com/cursor/plugins) commit. Tests, packing and `pnpm run pi` rebuild `skills/`, `agents/`, `docs/` and `vendor/` from that commit and `overlay/`. The first build fetches upstream files; later builds use `node_modules/.cache/pi-pstack/`.

Edit `overlay/`, not generated files. Its worktree audit patch checks Pi sessions before marking a worktree safe to delete. Sync fails on an unmapped agent field, a skill name collision or a patch that no longer applies.

Moving the pin bumps the patch version and updates the changelog. The daily [sync workflow](https://github.com/holybaechu/pi-extensions/blob/main/.github/workflows/pstack-sync.yml) opens or updates a PR and dispatches CI. Submit overlay fixes separately: sync rebuilds its branch from main.

## License

GPL-3.0-only for this package's own code and files. The skills, agents and docs come from pstack under the MIT license; see `vendor/LICENSE` in the published package.
