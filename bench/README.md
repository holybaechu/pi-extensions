# Bench

The shared harness that measures whether a change to an extension makes Pi cheaper on real tasks without solving fewer of them. Each experiment pairs arms on the same tasks through [Harbor](https://harborframework.com/docs). An arm is the extension packed from a git ref, or the working tree, or stock Pi with a settings preset.

This dir holds the harness and the task sources. Each package with a bench keeps its own part under `extensions/<name>/bench/`:

- `suite.toml`: the task sources it runs and how it picks their tasks.
- `<name>.py`, with `-` as `_`: its `Extension`, the checks and hooks that only it needs (`pi_bench/extension.py`).
- `frozen.json`, `preregistration.md` and `README.md`: its pinned tasks, its pre-registration template, and its tiers and results.
- `runs/`, `jobs/` and `results/`: its experiments, Harbor's jobs, and the committed results.

Each package's tiers and results are in its own README: [pi-shellmode](../extensions/pi-shellmode/bench/README.md), [pi-palimpsest](../extensions/pi-palimpsest/bench/README.md).

## Prerequisites

- Docker, git with LFS, and [uv](https://docs.astral.sh/uv/). `mise install` at the repo root installs uv.
- A Claude subscription token (`sk-ant-oat…`) in `~/.config/pi-bench/anthropic-token`, readable only by you. Set `PI_BENCH_TOKEN_FILE` to use another path. Every package uses the same file.

## Commands

Run every command from the repo root as `uv run --project bench bench <package> <command>`. `<package>` is a package with a bench, and `bench <package> -h` lists its commands. Each line below is the part after `bench`:

```sh
<package> fetch                         # ShellBench and AutomationBench task dirs, for the sources the package runs
<package> oracle swe-rebench            # each task's reference solution passes (no model calls)
<package> dry --baseline pi:default     # each arm against a local stub with a fake token, and each arm's first-request size (no model calls)
<package> dry --baseline pi:default -n 1 --tasks <source:name> --judge-task ""   # the smallest dry: one task, one arm at a time, no judge
<package> calibrate --baseline pi:default --model claude-sonnet-5-5   # prints the run count and time; add --yes to start
<package> calibrate --baseline pi:default --model claude-sonnet-5-5 --tasks <source:name> --reps 3   # more runs of chosen tasks
<package> status                        # done, errored, remaining, paused
<package> freeze <calibration>          # picks the calibrated sources' quotas into frozen.json and keeps every other source's
<package> ab --baseline <spec> --model claude-sonnet-5-5 --split heldout --prereg <file> --yes   # --candidate <spec>; default the working tree
<package> ab --baseline released=main default=pi:default --model claude-sonnet-5-5 --split heldout --prereg <file>   # several baselines, each named
<package> report --out <name>           # runs.jsonl and report.md, copied to extensions/<package>/bench/results/<name>
<package> rejudge                       # judges 10 saved ShellBench runs again and prints the flip rate
<package> pin-list automationbench bench/automationbench/fresh.txt --split fresh --out <file>   # a task list file, pinned with its digests
```

A spec is a git ref, `worktree`, or a stock preset: `pi:default`, `pi:codemode` or `pi:direct`. `dry` and `calibrate` take `--baseline` with no default. `pi:default` and `pi:codemode` reach a task's MCP tools through codemode scripts, Pi's default. `pi:direct` declares each one to the model. Pi turns its `codemode` tool on only for a server reached through it, so `pi:direct` has `read`, `bash`, `edit`, `write` and the MCP tools, and no `codemode`.

`freehand` is Microsoft's Freehand harness at the commit `bench/pyproject.toml` pins, run by its own Harbor adapter through `pi_bench/freehand_agent.py`. Freehand's code is unchanged. The bench sends the subscription token through a proxy in the container (`pi_bench/freehand_proxy.py`) on the terms Pi's provider uses, installs the `anthropic` SDK its Claude provider imports, registers the task's MCP servers for `freehand mcp`, and gives it the model's real prices and the Pi arms' reasoning effort. `dry` does not cover it: smoke it with a one-task `probe`.

A git ref packs from the monorepo, with the package at `extensions/<name>/` or, before that move, at `packages/<name>/`, or from the package's own repo before the monorepo. The package's tree is the same object on every side of these moves, so a ref from any of them packs to the same tar. A ref that names no commit, or holds no such package, is refused before anything is created.

`calibrate` and `ab` run in the background and survive closing the terminal. A usage or rate limit pauses the queue until the limit resets, then the runs pick up again. A lost network connection pauses it too, for 5 minutes and then longer each time, and its attempts use none of a run's 3 retries. To pick up after a crash, a reboot or `stop`, run this; it is safe to run twice:

```sh
<package> resume
```

To run calibrate, freeze and an A/A run one after another while you are away, write the steps to a file and start a chain. Each step is `{"argv": [command and args, without the package], "exp": its --name or null}`, and paths in `argv` are relative to `bench/`. Run the second line again after a crash or a reboot; it is safe to run twice:

```sh
<package> chain <name> --steps <file>   # checks every step, then runs them in the background
<package> chain <name>                  # picks up where it stopped
<package> chain <name> --status
```

Tests, from the repo root: `uv run --project bench pytest`. It runs the harness's tests in `bench/tests/` and each package's in `extensions/<name>/bench/tests/`.

## Probe

A probe is exploratory. It has no pre-registration and no split, so its table can suggest what to pre-register but is never a result. To test a change on a few chosen tasks, give it any arms, the tasks and the reps:

```sh
<package> probe <name> --arms <spec> pi:default --tasks <source:name> --reps 2 --model claude-opus-5-5 --reference <exp> --yes
<package> probe <name>                  # its table so far
```

An arm is a git ref or `pi:<preset>`, named after it (`exp-cap-tail`, `default`) or as `name=spec`. A task is a candidate or confirm task, as `dry --tasks` takes it. The runs go under `extensions/<package>/bench/runs/probe-<name>` and run in the background like `ab`'s, with the same token file, limit pauses, reruns and `status`, `resume` and `stop`. Run `probe <name>` again for each task's table: solved runs, then the median cost, turns, output tokens and truncation notices in the tool results of the transcript. Rows marked `ref:` are the same tasks' runs in the reference experiment, a name under the package's `runs/` or `results/`, or a path. A reference under `results/` has no transcripts, so its truncation notices show as `-`.

## Multi-step tasks

A task whose `task.toml` lists `[[steps]]` makes one request per step. A source with `resume = true` in `suite.toml` continues one Pi session through every step, as one user's requests do. Each step has its own check, and the reward is the mean over the steps, so a run solves the task only when every step passes. The supervisor gives a run its source's time cap once per step. `dry` expects a tool call and an answer per step. A user comes back to a session minutes or hours later, after the provider's prompt cache has expired, and a step that follows the one before at once never sees that: `ab --idle SEC/EVERY` makes every EVERY-th step that continues the session wait SEC seconds first, inside its agent phase, with the step's timeout raised by SEC. The wait is in the plan, and each run's `settings` records it. `dry` never waits. The report counts each step's requests once and the session once.

## Reading a report

Each run in `runs.jsonl` carries cost, tokens, turns and time, and, from Pi's session file:

- `peak_prompt_tokens`: the largest input plus cache read plus cache write over the run's requests.
- `edits` and `undos`: the context edits an extension applied, and those it undid because the next request failed. Pi's own omission of a failed attempt before a retry counts as neither.
- `edit_rewrite_tokens`: what the request after each edit wrote to the prompt cache beyond what its prompt added, once the edit's own cut is counted back: the cache the edit made it write again instead of reading. The report's `rewritten after edits` column sums it per arm.
- `request_errors`: each failed request's HTTP status where the message starts with one, its first line, and the edits before it.
- `handoff`: the handoff note's grade, ok, missing or malformed, on a source with `handoff = true`. Its runs start with one more line, in every arm: a request to write a handoff note to `~/handoff.md` when done. A task that runs long can push that line out of context.

`report.md` gives R and the gate, overall and per source. When some run has a peak prompt, it also gives each arm's median peak prompt and its edit, undo, error and handoff totals, and a calibration's table gets a peak prompt column.

## AutomationBench tool schemas

Upstream's schemas mark every parameter required, even one with a default. `fetch` also builds each task with plain schemas, which require only the parameters with no default, as a FastMCP server would. The world, rubric and server stay the same, and a call that leaves a parameter out gets its default. `--tool-schemas plain` on `ab`, `dry` or `probe` runs that build of the same frozen tasks. `ab` refuses a plain build that requires other parameters than those, or that differs from the frozen task in anything else. The plan records the choice, the report header names it, and each AutomationBench row of `runs.jsonl` carries it.

## Environment

Every arm runs Pi 1.10.0, the version the workspace catalog pins. Before Pi installs, every arm's container gets `python3` and `jq`, as a user's machine would have them, and `dry` checks both run. Results recorded before this change ran without them in some task images.

## Grading

A SWE-rebench verifier runs the task's tests, then collects their reports from the build's report dirs, where the agent's own test runs also write. Before the verifier runs, the bench deletes every Maven Surefire, Maven Failsafe and Gradle test report dir in the container (`pi_bench/grading.py`), so the grade comes from the verifier's run alone. It lists the dirs it deleted in the trial's `verifier/cleared-reports.txt`. A package turns this on with `verifier = "pi_bench.grading:FreshReports"` in its `swe-rebench` source.

## Rules

- Pre-register first: copy the package's `preregistration.md`, fill it in, commit it, then run `ab`.
- At most 3 tasks run at once.
- Sonnet 5.5 for everyday decisions, Opus 5.5 before a release.
- No paid run without the owner's go-ahead.
- Commit only `runs.jsonl`, `report.md` and the filled-in pre-registration for each experiment.
