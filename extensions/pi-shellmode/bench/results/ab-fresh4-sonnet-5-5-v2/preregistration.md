# Pre-registration: ab-fresh4-sonnet-5-5-v2

- **Why.** Shellmode 2.0.0 (PR #37) cuts the tokens of Shellmode's own text: offline, `--list` by 34% and `--help` by 32% over 40 recorded AutomationBench tasks (o200k tokens). In the recorded 1.0.0 runs of `ab-fresh3-*-footer` that text (description, `--list`, `--help`) was 8.3% (Opus) and 11.1% (Sonnet) of MCP run cost, and in `ab-confirm-*-footer` 0.5-0.8% of coding run cost. No model has run 2.0.0. Its `--list` states a required flag with `*` and leaves the type off a string flag, which a model could misread, and a shorter text that draws one more call can cost more than it saves. The coding runs are here because the shell's description changes on every task. Sonnet and Opus run as separate experiments; the README claims only what holds on both.
- **Change.** Commit 0a59022. `--list` and `--help` state each flag once; `shellmode --list` prints one line per group; an MCP server that connects late no longer makes Pi send the shell's description again; requests leave out Pi's `mcp_servers` and `codemode` sections when the description lists their servers; the Shellmode section is shorter, and one line when only `read` is there to run; the compact view of a call's JSON indents by one space; the notice after cut output is shorter. What other commands print is unchanged.
- **Question.** On MCP tasks, does 2.0.0 cost less than 1.0.0 (`v1`), or at least no more, while solving no fewer? And how does it compare with Freehand (`freehand`)?
- **Candidate.** pi-shellmode at the launch commit, packed from the working tree, which holds this prereg: 2.0.0 as PR #37 has it. `git diff 0a59022 <launch> -- extensions/pi-shellmode/src libs/*/src` must be empty.
- **Baselines.** Each is judged separately.
  - `v1` = the tag pi-shellmode@1.0.0 (8a1f18e8ab4ea513eeaef2b2a1a72658a0b80670), as released.
  - `freehand` = Freehand at microsoft/FreeHand@3a712af82a5a0f3f7097563b7dceae0489e2ed9e (freehand-ai 0.1.5), run by its own Harbor adapter through `bench/pi_bench/freehand_agent.py`. Freehand's code is unchanged. The bench adds only what the adapter leaves out or pins for other models:
    - Transport: the adapter sends an API key; the subscription token goes through `bench/pi_bench/freehand_proxy.py` in the container, which sends it as Bearer with the OAuth betas and the Claude Code identity line ahead of the system prompt. Pi's own provider does the same for the Pi arms. Requests and responses are otherwise unchanged, and the proxy logs each request's model, thinking, effort, cache_control and tool names.
    - The `anthropic` SDK 1.17.0 in the container, which Freehand's Anthropic provider imports and the adapter does not install.
    - MCP: the task's server in `~/.freehand/config.json`, `freehand` on PATH running the pinned source's CLI (`freehand mcp tools|call`), and the `<mcp_servers>` note Freehand's own session puts ahead of the first message. The adapter declares no MCP support.
    - Reasoning effort `medium`, which Pi 1.10's default thinking level gives the Pi arms (the adapter's default is high). Freehand's Anthropic provider sends adaptive thinking with that effort.
    - Status-line prices: the model's real rates (the bench's PRICES, cache writes included), in place of the adapter's flat GPT rates. The cost the bench records is Freehand's own sum at those rates.
    - Everything else is Freehand's default: one `bash` tool, its prompt.md, context self-management with automatic compaction off, cache keepalive on (billed and counted).
- **Model.** claude-sonnet-5-5. Pi arms at Pi 1.10.0 defaults; Freehand as above.
- **Split and reps.** fresh, 5 reps per task and arm, as the rule below asks of a change to the command surface, source automationbench. Tasks from `extensions/pi-shellmode/bench/fresh4.json` (2e0345db883d1017dde1003c418df6a69b51b369551e20281f9398130c0a024d): 40 tasks `generate.py pick_fresh_set(n=4)` drew by seed, continuing `pick_fresh()`'s order past the 120 tasks of `freehand.json`, `fresh2.json` and `fresh3.json`, with the same skip of a task whose untouched world already passes. They come from four domains (finance, hr, marketing, support). No model run of any arm chose or ordered them, and none ran them before. With 40 tasks, p comes from 50,000 random sign flips. This split counts as a confirm split: a WIN here is a README result.

## Decision

- **Primary statistic.** R = geometric mean over tasks of (median candidate cost / median baseline cost). The p-value is from a two-sided paired sign-flip test on the per-task log ratios: exact for 20 tasks or fewer, otherwise 50,000 random flips.
- **Rule.**
  - WIN if R ≤ 0.90 and p < 0.05.
  - LOSS if R ≥ 1.10 and p < 0.05.
  - Otherwise no difference.
  - The fresh split counts as confirm: a WIN here is a result.
- **Below the WIN threshold.** Fixed before any run, because the expected saving is smaller than 10%: with R < 1, p < 0.05 and a passed gate against `v1`, the report says "cheaper, below the WIN threshold" and gives R. It is not a WIN and earns no README claim of a win.
- **What it decides.** A LOSS or a failed gate against `v1` in any of the four `*-v2` experiments is reported to the owner as a reason not to release 2.0.0 as it is. The Freehand comparison does not bear on the release. Four gates against `v1` at 0.05 each can fail by chance, and the report says so.
- **Sources.** Primary: automationbench. Guard: none. Left out: swe-rebench, shellbench, terminal-bench, which are not MCP tasks and not in this split; `ab-confirm-sonnet-5-5-v2` runs the first two.
  - Every source in the split is in exactly one of the three. With all primary, which is the default, Guard and Left out are none, and the rule and the gate cover every task.
  - With one primary source, the rule applies to R over its tasks and the solved gate to its (task, rep) pairs.
  - Name one primary source from the diff alone, before any run of the change: only its tasks can reach the changed code. Results already seen for the change do not justify it.
  - A guard source checks for harm only. It fails when its R ≥ 1.10 with p < 0.05, or when its solved gate fails. When more than one source is run, the all-task solved gate guards too. A WIN with a failed guard is reported as a LOSS.
  - A source may be left out of the run only when the candidate cannot behave differently there. State the proof: the changed code runs only inside a `shellmode` call, no task of that source gives `shellmode` a tool to call, and on its tasks the first request (system prompt and tool declarations) is identical in both arms.
  - A change to the `shellmode` command surface registers AutomationBench as primary at 5 reps, since only its tasks call `shellmode`.
  - A change every task sees, such as the prompt or shell output handling, keeps every source primary.
  - A source needs at least 6 tasks for its p to fall below 0.05. On dev, SWE-rebench has 4.
- **Solved gate.** Pair each (task, rep) graded in both arms. W counts the pairs only the candidate solved, L the pairs only the baseline solved. Pairs both arms solved or both failed do not count. The gate FAILS when the exact one-sided sign test gives p < 0.05 that the candidate solves fewer, with p the chance that W + L fair coin flips give W or fewer heads. With W + L = 0, p is 1. A WIN that fails the gate is reported as a LOSS.
- **Exclusions and reruns.**
  - The runner reruns limits, watchdog kills and infra errors on its own. After 3 errors a run is given up, then excluded and listed.
  - An agent timeout counts as unsolved, with its cost.
  - A task without a graded run with a recorded cost in both arms drops out of R. Its runs still count in the gate.
  - Nothing else is rerun or dropped.
- **Expected effect.** Against v1, R near 0.96 on both models if the model behaves the same, so a WIN (R ≤ 0.90) is not expected. In `ab-fresh3-*-footer` the standard error of the mean log ratio at 3 reps was 0.023 (Opus) and 0.013 (Sonnet), so an effect this small is likely to show on Sonnet and may not on Opus. Against Freehand, R near 0.68 to 0.76.
- **Noise floor.** Held-out on Sonnet 5.5, from the A/A run in `extensions/pi-shellmode/bench/tests/fixtures/reports/aa-heldout-sonnet-5-5-20261206`: both arms cb96996, 3 reps, 144 runs. Another split or model needs its own A/A.
  - R = 1.062, two-sided p = 0.34.
  - The per-task log ratios have a standard deviation of 0.277, and single tasks ranged from 0.76 to 2.61. SWE-rebench spreads most, with 0.44 against 0.13 for AutomationBench and 0.07 for ShellBench.
  - The gate passed with 52 against 49 solved over 72 pairs, p = 0.79.
  - The same code solved fewer runs later in the run: 55 of 72 among each task's 3 earliest runs, 46 of 72 among its 3 latest. `ab` starts both arms of a rep within minutes of each other, so the gate compares only runs that ran side by side.
  - A per-source rule needs each source's own noise figure, from the report's By source table of an A/A on the same model. Here, per source over 8 tasks: AutomationBench R = 0.932, p = 0.15; ShellBench R = 1.070, p = 0.023; SWE-rebench R = 1.201, p = 0.35. Every gate passed.
- **Stop rule.** Run every planned run once to a final outcome or give-up. No peeking, no early stop, no added reps.
- **Several baselines.** The rule and the gate apply to the candidate against each baseline separately.
- **Tokens.** Secondary, not part of the rule: runs.jsonl records each run's input, cache-read, cache-write and output tokens, and the summary gives each arm's per-task medians. Cost weighs them at the model's rates and decides.

## Judge

Fixed on 2026-12-05 for every experiment, from the calibrations in `frozen.json`.

- **Judge model.** claude-sonnet-5-5 at thinking high, in plain Pi 1.7.0, the same for both arms.
- **Why.**
  - Opus judges unless it costs more than the run it grades.
  - On the 14 judged runs of calibrate-sonnet-5-5-20261205-073338, Opus cost more on every one: a median of $0.754 against a median agent cost of $0.074.
  - On the 27 top-up runs, Sonnet cost a median of $0.252 against $0.073. That is still more than the run, but no cheaper judge is allowed.
- **Judge noise.** `rejudge` on the first 10 judged calibration runs, 3 passed and 7 failed, 87 rubric items in all:
  - Opus judging again: 0 of 10 verdicts and 0 of 87 items changed.
  - Sonnet against Opus's verdicts: 0 of 10 verdicts and 1 of 87 items changed.
  - Ten runs only show the flip rate is likely under 30%.
- Judge cost is recorded separately and never enters R.

We compare per-task medians as log ratios, not round means or raw dollar differences.
