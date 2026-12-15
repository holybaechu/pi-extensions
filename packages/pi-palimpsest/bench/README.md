# Bench

Does Palimpsest make Pi cheaper on real tasks without solving fewer of them? Each experiment pairs the working tree against stock Pi on the same tasks, through [Harbor](https://harborframework.com/docs). It ports epsilon's bench (holybaechu/pi-shellmode) with the tiers below.

| tier | question | tasks | cost |
|---|---|---|---|
| 0, smoke | Does an edit apply, and do the requests after it go through, on each model? | `smoke/`: one small task | at most $0.95 Sonnet, $1.90 Opus, $3.80 Fable per run; `smoke` prints the bound |
| 1, guard | On tasks whose context stays small, does Palimpsest cost no more and solve no fewer? | epsilon's 24 held-out tasks, copied into `frozen.json` | $13.30 and $13.60 for the two held-out A/Bs run here on Sonnet; epsilon measured $51 on Opus |
| 2, benefit | Once context passes 100,000 tokens, does Palimpsest cost less? | Terminal-Bench-Science 0.1.0: 12 `long` and 3 `long-dev` tasks | about $450 in all, estimated from a 3-task pilot ($6.13) |
| 3, errands | In one long session of unrelated requests, as a personal agent has, does Palimpsest cost less? | `errands/`: 2 hand-written tasks of 14 requests each | $8.71 for the A/B of 3 reps run here on Sonnet |

## Prerequisites

- Docker, git with LFS, and [uv](https://docs.astral.sh/uv/). `mise install` at the repo root installs uv.
- A Claude subscription token (`sk-ant-oat…`) in `~/.config/palimpsest-bench/anthropic-token`, readable only by you. Set `PALIMPSEST_BENCH_TOKEN_FILE` to use another path.

Run every command from the repo root as `uv run --project bench python bench/cli.py <command>`:

```sh
fetch                                   # ShellBench and AutomationBench task dirs
oracle swe-rebench                      # each task's reference solution passes (no model calls)
oracle shellbench                       # the judge is off, so this checks only that each reference solution runs
oracle automationbench
oracle terminal-bench-science
oracle errands
dry                                     # each arm against a local stub with a fake token, and each arm's first-request size (no model calls); --baseline as in ab
smoke --models claude-sonnet-5-5 claude-opus-5-5 claude-fable-5-2   # prints the plan and its cost bound; add --yes to run
calibrate --model claude-sonnet-5-5     # prints the run count and time; add --yes to start
calibrate ... --tasks <source:name>...           # one more run of chosen tasks; --reps for more
calibrate ... --baseline worktree --tasks <source:name>... --name editcheck-<model>   # Palimpsest alone; `report` counts its edits
status                                  # done, errored, remaining, paused
freeze <calibration>...                 # picks the calibrated sources' quotas into frozen.json and keeps every other source's
pin errands                             # writes every errands task into frozen.json with its digests; no calibration
rejudge                                 # judges 10 saved ShellBench runs again and prints the flip rate
ab --baseline pi:default --model claude-sonnet-5-5 --split heldout --prereg <file> --yes   # a spec is a git ref or pi:default (stock Pi); --candidate <spec>; default the working tree
ab --baseline released=main default=pi:default ...   # several baselines, each named; the report compares the candidate with each
report --out <name>                     # runs.jsonl and report.md, copied to bench/results/<name>
```

To run calibrate, freeze and an A/A run one after another while you are away, write the steps to a file and start a chain. Each step is `{"argv": [cli args], "exp": its --name or null}`, and paths in `argv` are relative to `bench/`. Run the second line again after a crash or a reboot; it is safe to run twice:

```sh
chain <name> --steps <file>             # checks every step, then runs them in the background
chain <name>                            # picks up where it stopped
chain <name> --status
```

`calibrate` and `ab` run in the background and survive closing the terminal. A usage or rate limit pauses the queue until the limit resets, then the runs pick up again. A lost network connection pauses it too, for 5 minutes and then longer each time, and its attempts use none of a run's 3 retries. To pick up after a crash, a reboot or `stop`, run this; it is safe to run twice:

```sh
uv run --project bench python bench/cli.py resume
```

Tests: `uv run --project bench pytest bench`.

## Tier 0: smoke

`smoke` runs `smoke/` once per model with the working tree, in the foreground, with the verifier off. The task reads a 200 KB log, asks the agent to remove that read's result through Palimpsest's context file, then runs two short commands, so later requests replay the edited context. That is where Fable 5.2 may answer 400 if it rejects replayed thinking blocks after an edit.

A run passes with at least one edit applied, none undone, and no failed request after the first edit. `bench/results/smoke-<time>/` gets `smoke.json` and `report.md`: per model, the verdict, edits, undos, each failed request's first line, turns and cost. The instruction names Palimpsest, so a smoke run measures nothing else and no telltale check applies to it.

## Tier 1: guard

`frozen.json` holds epsilon's frozen guard tasks verbatim: 8 held-out each from AutomationBench, ShellBench and SWE-rebench, plus 6 AutomationBench and 4 SWE-rebench dev tasks. Its `copied_from` names epsilon's commit and the file's sha256; epsilon's two `long` Terminal-Bench tasks were left out. The tasks were chosen on calibrations of Shellmode, not stock Pi, so nothing here needs a calibration: `fetch`, `dry`, then `ab --split heldout`. `ab` refuses a task whose digest or image moved since the freeze.

## Tier 2: benefit

Terminal-Bench-Science 0.1.0 is pinned by digest in `suite.toml`, with each excluded task's reason. Its tasks give the agent 8 hours; the bench caps them at 60 minutes.

1. `oracle terminal-bench-science`, then add each failing task to the exclude table.
2. `calibrate --sources terminal-bench-science --model claude-sonnet-5-5`: one `pi:default` run per candidate, 50 runs, about 17 h at `-n 3`.
3. `calibrate --baseline worktree --tasks <the 3 eligible tasks with the largest peak prompts> --name editcheck-<model>`: Palimpsest once on each, about $15. Stop here if `report` counts no edits. Then the A/B would measure only the prompt and the status line, so fix the prompt first.
4. `calibrate --tasks <eligible and near misses>...`: one more run of each task that qualified, and of each that did not but peaked at 50,000 tokens or more within 3,000 s. A near miss qualifies if its second run reaches 100,000. The eligible tasks' two runs give the long tier's noise floor in the pre-registration.
5. `freeze <calibrations>...`: a task is eligible when a `pi:default` run reached a 100,000-token prompt for $8 or less, within 3,000 s of its 3,600 s timeout. The highest median peak prompts are taken, then split into `long` and `long-dev` by a seeded sample. With fewer than 15 eligible, `long-dev` keeps 3 and `long` takes the rest, down to 8. With fewer than 11, `long-dev` is dropped and `long` takes every eligible task, at least 7; with fewer than 7, `freeze` refuses. It also refuses a calibration of another baseline for this source, so leave the edit check out.
6. `ab --baseline pi:default --split long-dev`, then `--split long`. Without a `long-dev` split, only the second.

Runs on this source start with one more line, in both arms: a request to write a handoff note to `~/handoff.md` when done. After the run the note is graded ok, missing or malformed. A task that runs long can push that line out of context, and the report counts the grades per arm.

## Tier 3: errands

`errands/` holds two hand-written tasks. Each is one Pi session through 14 unrelated requests: `side-projects` over one developer's small repos, `home-admin` over one person's home directory. Several requests need a whole 25 to 45 KB file once, such as a lease, a call transcript or a patch, and no later request needs it again. Stock Pi carries those reads to the last request. Palimpsest can drop them.

Each request is a Harbor step with its own check, and a step's check looks only at that step's work. The reward is the mean over the steps, and a run solves the task only when every step passes. Pi resumes the same session at each step. Each step gets 900 seconds. The handoff request is left out.

The tasks need no calibration. `pin errands` writes both into `frozen.json`, in the `errands` split, with their digests. `ab` refuses them after an edit until they are pinned again.

1. `oracle errands`: every step's reference solution passes.
2. `dry --tasks errands:side-projects errands:home-admin`.
3. `pin errands`, then `ab --baseline pi:default --model claude-sonnet-5-5 --split errands --prereg <file>`.

The cost estimate comes from the seeded files' sizes, not from a run. A careful agent gets about 220 KB of tool output in `side-projects` and 300 KB in `home-admin`. Count 3.5 to 4 characters a token, Pi's system prompt and tools at 5,914 characters, and about 700 tokens of the agent's own work a step. Then stock Pi's last request carries 66,000 to 74,000 tokens in `side-projects` and 86,000 to 97,000 in `home-admin`. An agent that also lists folders and reads files nearby gets more: 40% more output puts the peaks near 90,000 and 120,000. At 60 to 90 requests a run, a stock run on Sonnet 5.5 costs about $0.60 to $1.40. To measure instead of estimate, run `calibrate --tasks errands:side-projects errands:home-admin --model claude-sonnet-5-5` before the A/B.

Two tasks cannot reach significance. This tier is supporting evidence. It shows what Palimpsest does in a session like a personal agent's. It does not show that the difference is real, and it never counts as a win.

## Reading a report

Each run in `runs.jsonl` carries, from Pi's session file:

- `peak_prompt_tokens`: the largest input plus cache read plus cache write over the run's requests.
- `edits` and `undos`: Palimpsest's edits applied, and those it undid because the next request failed. Pi's own omission of a failed attempt before a retry counts as neither.
- `request_errors`: each failed request's HTTP status where the message starts with one, its first line, and the edits before it.
- `probe`: the handoff note's grade, on Terminal-Bench-Science only.

`report.md` gives each arm's median peak prompt and its edit, undo, error and probe totals above R and the gate. R and the gate are as in epsilon.

## Rules

- Pre-register first: copy `preregistration.md`, fill it in, commit it, then run `ab`.
- A win counts only on `heldout` or `long`. Dev runs are for iterating.
- At most 3 tasks run at once.
- Sonnet 5.5 for everyday decisions, Opus 5.5 before a release.
- No paid run without the owner's go-ahead.
- Commit only `runs.jsonl`, `report.md` and the filled-in pre-registration for each experiment, and `smoke.json` for each smoke run.
