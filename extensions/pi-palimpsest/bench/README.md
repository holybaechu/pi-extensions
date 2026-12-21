# Palimpsest benchmarks

Palimpsest trades extra cache writes after edits for fewer tokens on later requests. The [errands experiment](#tier-3-errands) measures that trade-off across multiple requests. It has only two tasks, so treat the [results](#results) as examples, not a general savings estimate.

See the [shared benchmark guide](../../../bench/README.md) for prerequisites, approval rules and commands. The original Shellmode benchmark supplied the guard tasks.

| tier | question | tasks | cost |
|---|---|---|---|
| 0, smoke | Does an edit apply, and do the requests after it go through, on each model? | `smoke/`: one small task | at most $0.95 Sonnet, $1.90 Opus, $3.80 Fable per run; `smoke` prints the bound |
| 1, guard | Does Palimpsest increase cost or reduce solves on short tasks? | Shellmode's 24 held-out tasks, copied into `frozen.json` | $13.30 and $13.60 for the two held-out A/Bs run here on Sonnet; Shellmode measured $51 on Opus |
| 2, benefit, retired | Once context passes 100,000 tokens, does Palimpsest cost less? | Terminal-Bench-Science 0.1.0: 12 `long` and 3 `long-dev` tasks. Not run: each task is one request, and the agent edits after a new request | about $450 in all, estimated from a 3-task pilot ($6.13) |
| 3, errands | Does trimming old output reduce cost across unrelated requests? | `bench/errands/`: 2 hand-written tasks of 14 requests each | $8.71 for the A/B of 3 reps run here on Sonnet |

## Files

- `suite.toml`: SWE-rebench, ShellBench, AutomationBench, Terminal-Bench-Science and the errands, with each source's candidates and freeze rule.
- `pi_palimpsest.py`: what `dry` checks only for Palimpsest. Its arm ends each turn's tool results with its status line, and a stock arm never does. Across the steps of an errands task, the status lines name one context file, and the edit the stub makes through that file at the second step applies after Pi restarts. It also gives the smoke verdict.
- `smoke/`: tier 0's task. `frozen.json`: the pinned tasks of tiers 1 and 3. `preregistration.md`: the template every A/B fills in first.
- `replay.ts`: replays real Pi sessions that ran Palimpsest, with no model calls. At each new request it says whether the note came and whether `src/note.ts` would send it now, and prices the edits after it: what the smaller context saved in cache reads until the session ended, against the cache the request after the edit wrote again. Prices are the ones each session was billed. `node extensions/pi-palimpsest/bench/replay.ts [files or dirs]` reads `~/.pi/agent/sessions` by default. It replays the notes that came, not how the agent would answer a different one, so it bounds what a change to the note avoids rather than measuring it.
- `results/`: the committed results.
- `tests/`: the tests of the above.

## Commands

Run every command from the repo root as `uv run --project bench bench pi-palimpsest <command>`. Each line below is the part after `bench`:

```sh
pi-palimpsest fetch                     # ShellBench and AutomationBench task dirs
pi-palimpsest oracle swe-rebench        # each task's reference solution passes (no model calls)
pi-palimpsest oracle shellbench         # the judge is off, so this checks only that each reference solution runs
pi-palimpsest oracle automationbench
pi-palimpsest oracle terminal-bench-science
pi-palimpsest oracle errands
pi-palimpsest dry --baseline pi:default   # each arm against a local stub with a fake token (no model calls)
pi-palimpsest smoke --models claude-sonnet-5-5 claude-opus-5-5 claude-fable-5-2   # prints the plan and its cost bound; add --yes to run
pi-palimpsest calibrate --baseline pi:default --model claude-sonnet-5-5   # prints the run count and time; add --yes to start
pi-palimpsest calibrate --baseline worktree --model claude-sonnet-5-5 --tasks <source:name> --name editcheck-<model>   # Palimpsest alone; `report` counts its edits
pi-palimpsest freeze <calibration>      # picks the calibrated sources' quotas into frozen.json and keeps every other source's
pi-palimpsest pin errands               # writes every errands task into frozen.json with its digests; no calibration
pi-palimpsest ab --baseline pi:default --model claude-sonnet-5-5 --split heldout --prereg <file> --yes
pi-palimpsest report --out <name>       # runs.jsonl and report.md, copied to results/<name>
```

## Tier 0: smoke

`smoke` runs `smoke/` once per model with the working tree, in the foreground, with the verifier off. The task reads a 200 KB log, asks the agent to remove that read's result through Palimpsest's context file, then runs two short commands, so later requests replay the edited context. That is where Fable 5.2 may answer 400 if it rejects replayed thinking blocks after an edit.

A run passes with at least one edit applied, none undone, and no failed request after the first edit. `results/smoke-<time>/` gets `smoke.json` and `report.md`: per model, the verdict, edits, undos, each failed request's first line, turns and cost. The instruction names Palimpsest, so a smoke run measures nothing else and no telltale check applies to it.

## Tier 1: guard

`frozen.json` holds Shellmode's frozen guard tasks verbatim: 8 held-out each from AutomationBench, ShellBench and SWE-rebench, plus 6 AutomationBench and 4 SWE-rebench dev tasks. Its `copied_from` names Shellmode's commit and the file's sha256; Shellmode's two `long` Terminal-Bench tasks were left out. The tasks were chosen on calibrations of Shellmode, not stock Pi, so nothing here needs a calibration: `fetch`, `dry`, then `ab --split heldout`. `ab` refuses a task whose digest or image moved since the freeze.

## Tier 2: benefit, retired

This tier is not run. Each Terminal-Bench-Science task is one request, however long its session grows, and what gets the agent to edit is the note Palimpsest adds after a new request. The status line alone almost never does: in 46 local sessions on Opus 5.5, the agent edited at 103 of the 149 requests the note followed and at 6 of the 155 it did not, and in the errands sessions on Sonnet 5.5 it never edited when only the status line named the large messages. A run here would get no note, so about $450 would measure Palimpsest's prompt section and status line, which the guard tier already measures for $13.

The steps below, the source in `suite.toml` and its freeze rules stay, for a change that makes the agent edit within one request. Run step 3's edit check first: it costs about $15 and says whether the rest is worth it.

Terminal-Bench-Science 0.1.0 is pinned by digest in `suite.toml`, with each excluded task's reason. Its tasks give the agent 8 hours; the bench caps them at 60 minutes.

1. `pi-palimpsest oracle terminal-bench-science`, then add each failing task to the exclude table.
2. `pi-palimpsest calibrate --baseline pi:default --sources terminal-bench-science --model claude-sonnet-5-5`: one `pi:default` run per candidate, 50 runs, about 17 h at `-n 3`.
3. `pi-palimpsest calibrate --baseline worktree --model claude-sonnet-5-5 --tasks <the 3 eligible tasks with the largest peak prompts> --name editcheck-sonnet-5-5`: Palimpsest once on each, about $15. Stop here if `report` counts no edits. Then the A/B would measure only the prompt and the status line, so fix the prompt first.
4. `pi-palimpsest calibrate --baseline pi:default --model claude-sonnet-5-5 --tasks <eligible and near misses>...`: one more run of each task that qualified, and of each that did not but peaked at 50,000 tokens or more within 3,000 s. A near miss qualifies if its second run reaches 100,000. The eligible tasks' two runs give the long tier's noise floor in the pre-registration.
5. `pi-palimpsest freeze <calibrations>...`: a task is eligible when a `pi:default` run reached a 100,000-token prompt for $8 or less, within 3,000 s of its 3,600 s timeout. The highest median peak prompts are taken, then split into `long` and `long-dev` by a seeded sample. With fewer than 15 eligible, `long-dev` keeps 3 and `long` takes the rest, down to 8. With fewer than 11, `long-dev` is dropped and `long` takes every eligible task, at least 7; with fewer than 7, `freeze` refuses. It also refuses a calibration of another baseline for this source, so leave the edit check out.
6. `pi-palimpsest ab --baseline pi:default --model claude-sonnet-5-5 --split long-dev --prereg <file>`, then `--split long`. Without a `long-dev` split, only the second.

This source sets `handoff = true`: its runs start with a request to write a handoff note when done, in both arms, and the report counts the note's grades per arm.

## Tier 3: errands

`bench/errands/` holds two hand-written tasks. Each is one Pi session through 14 unrelated requests: `side-projects` over one developer's small repos, `home-admin` over one person's home directory. Several requests need a whole 25 to 45 KB file once, such as a lease, a call transcript or a patch, and no later request needs it again. Stock Pi carries those reads to the last request. Palimpsest can drop them.

Each request is a Harbor step with its own check, and a step's check looks only at that step's work. The reward is the mean over the steps, and a run solves the task only when every step passes. Pi resumes the same session at each step. Each step gets 900 seconds. The handoff request is left out.

The tasks need no calibration. `pi-palimpsest pin errands` writes both into `frozen.json`, in the `errands` split, with their digests. `ab` refuses them after an edit until they are pinned again.

1. `pi-palimpsest oracle errands`: every step's reference solution passes.
2. `pi-palimpsest dry --baseline pi:default --tasks errands:side-projects errands:home-admin`.
3. `pi-palimpsest pin errands`, then `pi-palimpsest ab --baseline pi:default --model claude-sonnet-5-5 --split errands --prereg <file>`.
4. With idle gaps: `pi-palimpsest ab --baseline pi:default --model claude-opus-5-5 --split errands --idle 360/3 --prereg <file>`.

Steps run back to back, about 250 seconds for all 14, so the prompt cache never expires within a run. Real sessions are not like that. In 46 local sessions on Opus 5.5, a quarter of the edits came at a request whose cache had expired while the user was away, and most of what edits cost in cache writes came from edits that started where the cache entry had expired. Neither shows in a run without gaps. `--idle 360/3` waits 6 minutes, past Anthropic's 5-minute cache, before steps 4, 7, 10 and 13, so 4 of the 13 later requests find the cache cold, near the share in those sessions, and a run takes about 24 minutes longer. Real use there was Opus 5.5, so the gap A/B runs on it.

The report's `rewritten after edits` column is the cache the requests after Palimpsest's edits wrote again. Set it against the candidate's cache reads saved, the baseline's `cache_read_tokens` less the candidate's, to see whether its edits paid.

The cost estimate comes from the seeded files' sizes, not from a run. A careful agent gets about 220 KB of tool output in `side-projects` and 300 KB in `home-admin`. Count 3.5 to 4 characters a token, Pi's system prompt and tools at 5,914 characters, and about 700 tokens of the agent's own work a step. Then stock Pi's last request carries 66,000 to 74,000 tokens in `side-projects` and 86,000 to 97,000 in `home-admin`. An agent that also lists folders and reads files nearby gets more: 40% more output puts the peaks near 90,000 and 120,000. At 60 to 90 requests a run, a stock run on Sonnet 5.5 costs about $0.60 to $1.40. To measure instead of estimate, run `pi-palimpsest calibrate --baseline pi:default --tasks errands:side-projects errands:home-admin --model claude-sonnet-5-5` before the A/B.

Two tasks cannot reach significance. This tier is supporting evidence. It shows what Palimpsest does in a session like a personal agent's. It does not show that the difference is real, and it never counts as a win.

## Reading a report

Each run's record and the report are the harness's, described in [bench/README.md](../../../bench/README.md#reading-a-report). For Palimpsest, `edits` and `undos` are its own context edits, and `rewritten after edits` the cache the requests after them wrote again. The three original A/B reports under `results/` were written before the handoff note had its name, so their column reads `probe`.

## Rules

On top of the harness's rules:

- A win counts only on `heldout` or `long`. Dev runs are for iterating. With tier 2 retired, `heldout` is the guard's, so no tier can show that Palimpsest costs less: that needs many tasks of several requests each, and the errands tier has 2.
- Commit `smoke.json` for each smoke run, beside its `report.md`.

## Results

[Results](results/) include the three A/Bs and the smoke run recorded before the move into this repo, on Pi 1.7.0. Those arms ran without `python3` and `jq` installed in every container, which the harness's arms get on Pi 1.10.0.

[The idle-gap experiment](results/ab-errands-idle-opus-5-5/report.md) ran Palimpsest 0.2.0 against stock Pi 1.10.0 on Opus 5.5 with `--idle 360/3`. Its pre-registered rule SUPPORTS 0.2.0: R = 0.572 (side-projects 0.496, home-admin 0.659), all 12 runs solved every step, and its edits rewrote $0.86 of cache to save $4.00 in reads. Most of the saving is in cache writes: each cold step makes an arm write its whole context again, and Palimpsest's was about 55,000 tokens at its peak against stock Pi's 142,000.
