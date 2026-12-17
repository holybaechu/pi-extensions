<h1 align="center">pi-pstack</h1>

<p align="center">pstack's skills and agents for Pi, with pi-subagents running the subagents and pi-loop running <code>/loop</code>.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-pstack"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-pstack"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-pstack/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.10.0 or later" src="https://img.shields.io/badge/pi-1.10.0%2B-6f42c1"></a>
</p>

[pstack](https://github.com/cursor/plugins/tree/main/pstack) is Lauren Tan's set of agent workflows for Cursor: `/poteto-mode`, its playbooks and principles, and skills such as `/arena`, `/interrogate`, `/swarm` and `/how`. This package brings its skills and agents to Pi and leaves the Cursor-specific machinery to packages that already do it:

- [pi-subagents](https://www.npmjs.com/package/pi-subagents) runs every subagent a skill starts with Cursor's `Task` tool.
- [pi-loop](https://www.npmjs.com/package/@holybaechu/pi-loop) runs `/loop`, which the autonomous-run and autopilot playbooks use.
- [pi-jobs](https://www.npmjs.com/package/@holybaechu/pi-jobs), or any other wake mechanism, wakes the session for the next iteration of a loop.

## Try it

```bash
pi install npm:pi-subagents
pi install npm:@holybaechu/pi-loop
pi install npm:@holybaechu/pi-jobs
pi install npm:@holybaechu/pi-pstack
pi install npm:@juicesharp/rpiv-ask-user-question   # optional: a dialog for pstack's multiple-choice questions
```

You need Pi 1.10.0 or later. In an interactive session, pi-pstack warns at startup when pi-subagents or pi-loop is missing. Start with `/poteto-mode <task>`, or `/setup-pstack` to pick the models each role uses.

## What it adds

- **Skills.** All of pstack's skills except `make-bot-ui`, which drives a Grok bot, plus `deslop`, `control-cli` and `control-ui` from Cursor's `cursor-team-kit` plugin, which pstack's skills call. Each one is a command, `/poteto-mode`, `/how` and so on, as in Cursor, and `/skill:<name>` works too. As in Cursor, the model does not load them by itself; a skill or your command does.
- **A Cursor-to-Pi map.** `skills/poteto-mode/references/pi-tools.md` tells the agent the Pi equivalent of each Cursor tool, model slug, path, and product feature that pstack names, and nothing else, so the skills stay as upstream wrote them. It maps the `Task` tool to pi-subagents' `subagent` tool and Cursor's `/loop` to pi-loop. Every session's system prompt points to it.
- **Cursor names in subagent calls.** pi-pstack rewrites a `subagent` call's Cursor model slug, such as `claude-opus-5-5-xhigh-fast`, to Pi's `claude-opus-5-5:xhigh`, and runs a `generalPurpose` call as pi-subagents' `delegate`. It leaves a model id Pi already knows alone.
- **Agents.** pstack's `poteto-agent` and `comment-sicko`, as pi-subagents agents. `poteto-agent` may run for 4 hours instead of pi-subagents' 30 minutes. A skill's `generalPurpose` child runs as pi-subagents' `delegate` (see [Settings for delegate](#settings-for-delegate)).
- **Model sheet.** `/setup-pstack` writes the `pstack` key of Pi's `settings.json`, where Cursor uses `~/.cursor/rules/pstack-models.mdc`. A project's `.pi/settings.json` can override it. pi-pstack adds it to the system prompt in the rule's shape.
- **poteto-mode as a mode.** `/poteto-mode <task>` or `/skill:poteto-mode` loads the skill and turns poteto-mode on for the session, and `/poteto-mode off` turns it off. While it is on, every request's system prompt says to follow `poteto-mode` and the playbook it routes to, and to read the skill again once compaction has dropped it. The mode survives `/reload` and resume, and a subagent's session never has it. Unlike pstack on other harnesses, no session is routed to `poteto-mode` until you turn it on.
- **Review note.** In a session with poteto-mode on, the first `bash` call that runs `git commit`, `git push`, `gh pr create`, `gh pr merge`, `npm publish` or `pnpm publish` while no `deslop`, `no-comments` or `interrogate` skill has loaded gets a note in its result: run `deslop` and the `no-comments` review before the next ship step. A skill counts as loaded once a tool call names its `skills/<name>/SKILL.md` or the user runs `/skill:<name>` or `/<name>`. The note never blocks the command and comes once per session.
- **Path skills.** The first `read`, `edit` or `write` of a `.ts` or `.tsx` file adds a note to the tool result that tells the agent to load `typescript-best-practices`.

pstack asks some questions as multiple choice, such as `/setup-pstack`'s model budget. With [rpiv-ask-user-question](https://www.npmjs.com/package/@juicesharp/rpiv-ask-user-question) installed, the agent asks them in a dialog through its `ask_user_question` tool; without it, in plain text. Do not install it next to another extension that registers `ask_user_question`, such as upstream pstack-claude's Pi extension, because Pi refuses to start with two.

## Settings for delegate

pi-subagents' `delegate` stands in for Cursor's `generalPurpose` subagent. By default it sees no skills, gets a fixed tool list, and skips `~/.pi/agent/AGENTS.md`, so the agent names a skill's file in the task when the child needs one. To give `delegate` the parent's skills, tools and global instructions instead, add this to `~/.pi/agent/settings.json`:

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

The repository holds no copy of pstack. `upstream.json` pins a commit of [cursor/plugins](https://github.com/cursor/plugins) and names the directories to take from it: the `pstack` plugin and the three `cursor-team-kit` skills. `scripts/sync.ts` builds `skills/`, `agents/`, `docs/` and `vendor/` from them plus `overlay/`: `overlay/skills/` adds `pi-tools.md`, and each patch in `overlay/patches/` fixes an upstream file that cannot work on Pi. The one patch makes `worktree-audit.sh` read Pi's sessions, so the worktree-cleanup playbook does not call a worktree in use safe to delete. Packing the package runs it, so the published package carries the built files. `pnpm test` and `pnpm run pi` run it too. The first run fetches the commit's `pstack/` directory into `node_modules/.cache/pi-pstack/`; later runs build from that cache.

```bash
pnpm run sync                       # build from the pinned commit
pnpm run sync --latest              # pin the newest commit that touches those directories
pnpm run sync --commit <full sha>   # pin one commit
```

Moving the pin bumps the package's patch version and adds a changelog entry. The build fails when an upstream agent gains a frontmatter field that has no pi-subagents mapping yet, when a `cursor-team-kit` skill has the name of a pstack skill, or when a patch no longer applies.

The [Sync pstack](https://github.com/holybaechu/pi-extensions/blob/main/.github/workflows/pstack-sync.yml) workflow runs once a day. When cursor/plugins has a new commit that touches those directories, it moves the pin and opens a pull request as github-actions[bot], or updates the open one. The pull request links upstream's changes, and the workflow then dispatches CI on it, which builds the package and runs its tests. Fix `overlay/` in its own pull request to main, because each sync run rebuilds the sync branch from main.

## License

GPL-3.0-only for this package's own code and files. The skills, agents and docs come from pstack under the MIT license; see `vendor/LICENSE` in the published package.
