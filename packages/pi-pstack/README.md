<h1 align="center">pi-pstack</h1>

<p align="center">pstack's skills and agents for Pi, with pi-subagents running the subagents and pi-loop running <code>/loop</code>.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-pstack"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-pstack"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/packages/pi-pstack/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.10.0 or later" src="https://img.shields.io/badge/pi-1.10.0%2B-6f42c1"></a>
</p>

[pstack](https://github.com/michael-denyer/pstack-claude) is a set of agent workflows: poteto-mode, its playbooks and principles, and skills such as `arena`, `interrogate`, `swarm` and `babysit`. Its skills are written for Claude Code. Upstream's own Pi extension implements subagents, wakeups and `/loop` itself. This package ships the same skills and agents and leaves that work to packages that already do it:

- [pi-subagents](https://www.npmjs.com/package/pi-subagents) runs every subagent a skill asks for.
- [pi-loop](https://www.npmjs.com/package/@holybaechu/pi-loop) runs `/loop`, which `babysit` and the autopilot playbooks use.
- [pi-jobs](https://www.npmjs.com/package/@holybaechu/pi-jobs), or any other wake mechanism, wakes the session for the next iteration of a loop.

## Try it

```bash
pi install npm:pi-subagents
pi install npm:@holybaechu/pi-loop
pi install npm:@holybaechu/pi-jobs
pi install npm:@holybaechu/pi-pstack
```

You need Pi 1.10.0 or later. Do not install upstream pstack (`git:github.com/michael-denyer/pstack-claude`) next to it, because both ship the same skills. In an interactive session, pi-pstack warns at startup when pi-subagents or pi-loop is missing.

## What it adds

- **Skills.** All of upstream's skills, unchanged except for `skills/poteto-mode/references/pi-tools.md`. The skills send the agent to that file for the Pi equivalent of each Claude Code tool. This package's copy maps the `Agent` tool to pi-subagents' `subagent` tool, `ScheduleWakeup` to a one-shot wake such as pi-jobs' `schedule_wake`, the `loop` skill to pi-loop, and each Claude model alias to a Pi model id.
- **Agents.** Upstream's `poteto-agent`, `comment-sicko`, `thermo-nuclear-review-subagent` and `thermo-nuclear-code-quality-review-subagent`, as pi-subagents agents. Each one is `pstack.<name>` with the alias `pstack:<name>`, so a skill's `subagent_type: "pstack:poteto-agent"` works as written. A skill's `general-purpose` child runs as pi-subagents' `delegate` (see [Settings for delegate](#settings-for-delegate)).
- **Session routing.** At every agent start, the system prompt gets the poteto-mode mandate that Claude Code's session hook adds, the `pstack-models.md` override sheet, and a pointer to `pi-tools.md`. Background subagents get the sheet and the pointer but not the mandate. Foreground subagents load no extensions, so they get neither. A `session hook: off` line in the sheet turns the mandate off.
- **Path skills.** The first `read`, `edit` or `write` of a `.ts` or `.tsx` file adds a note to the tool result that tells the agent to load `typescript-best-practices`, as Claude Code does for a skill with `paths:`.

Upstream's `ask_user_question` tool is not included. The agent asks in plain text unless another extension provides that tool.

## Settings for delegate

pi-subagents' `delegate` stands in for Claude Code's `general-purpose` subagent. By default it sees no skills, gets a fixed tool list, and skips `~/.pi/agent/AGENTS.md`, so the agent names a skill's file in the task when the child needs one. To give `delegate` the parent's skills, tools and global instructions instead, add this to `~/.pi/agent/settings.json`:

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

## Model sheet

`/skill:setup-pstack` writes the sheet, `pstack-models.md` in the Pi agent directory (`~/.pi/agent`, or `$PI_CODING_AGENT_DIR`). A `.claude/pstack-models.md` at a repository's root replaces it in that project. The sheet names models by Claude alias (`opus`, `sonnet`, `fable`, `haiku`), and `pi-tools.md` lists the Pi model id for each alias on each provider. To point an alias at another model, add a line such as:

```text
pi models: opus=openai-codex/gpt-6.2-sol, fable=openai-codex/gpt-6.2-astra
```

## Staying in sync with upstream

`skills/`, `agents/` and `vendor/` are generated. Do not edit them. `upstream.json` pins the upstream release they came from, and `overlay/` holds the files this package adds or replaces.

```bash
pnpm run sync                    # rebuild from the pinned release, after you edit overlay/
pnpm run sync --tag v0.9.189     # move to one release
pnpm run sync --latest           # move to the newest release
pnpm run sync --source ../pstack-claude   # build from a local upstream checkout
```

Moving to a new release bumps the package's patch version and adds a changelog entry. The sync fails when an upstream agent gains a frontmatter field that has no pi-subagents mapping yet.

The [Sync pstack](https://github.com/holybaechu/pi-extensions/blob/main/.github/workflows/pstack-sync.yml) workflow runs every hour. When upstream has published a release, it runs the sync and opens a pull request, or updates the open one. github-actions[bot] opens it, so turn on the repository setting "Allow GitHub Actions to create and approve pull requests". A push by github-actions[bot] starts no workflow, so the sync workflow then dispatches CI on the sync branch, and its checks show on the pull request. Fix `overlay/` in its own pull request to main, because each sync run rebuilds the sync branch from main. CI reruns the sync at the pinned release and fails when the committed files differ.

## License

GPL-3.0-only for this package's own code and files. The skills, agents and files under `vendor/` come from upstream pstack under the MIT license; see `vendor/LICENSE`, `vendor/NOTICE.md` and `vendor/NOTICE-skills.md`.
