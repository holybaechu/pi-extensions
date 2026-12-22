# Pre-registration: ab-fresh3-sonnet-5-5-footer

- **Why.** Issue #22. The A/B of two description lines (`ab-*-issue-22`) found no gain, and on Opus AutomationBench a 9% cost rise from extra size checks. In the same runs, 1.0.0 cost 13% (Opus) and 18% (Sonnet) more than Freehand on the 20 coding tasks (R 1.132 p 0.008, R 1.179 p 0.003; not preregistered). A read of those transcripts: the gap is fatter turns, not more turns (Pi made 6-11% fewer model calls). Shellmode's results carry 24% more characters per run on both models, and that text is written to the cache and re-read on every later turn: cache writes and reads are 80% (Opus) and 58% (Sonnet) of the dollar gap. Freehand's model caps more of its commands (66% vs 53% on Opus ShellBench) with smaller `head` counts. Freehand ends each result with `[exit N, Ts]` and adds a per-turn status line with context size and cost; Pi shows neither. The change gives the model each result's size as passive information, without an instruction, as the last change's "check sizes first" instruction drew extra calls. Every shell result gets it, so every source is primary. Sonnet and Opus run as separate experiments; the README claims only what holds on both.
- **Change.** Shellmode ends each shell result, on success and on error, with a line `[exit N · T · C chars]`: the exit code (0, or the code in Pi's status line), the command's wall time, and the characters of text before it (`src/footer.ts`, called from the shell tool's `execute` in `src/index.ts`; commit e85a9fd). The descriptions and prompts are unchanged. `docs/command.md` describes the line.
- **Question.** On MCP tasks, does the change cost no more than 1.0.0 (V) and solve no fewer, and against Freehand (F) does it cost less while solving no fewer?
- **Candidate.** pi-shellmode at the launch commit, packed from the working tree, which holds this prereg: 1.0.0 plus the change. `git diff pi-shellmode@1.0.0 <launch> -- extensions/pi-shellmode/src libs/*/src` must show only `src/footer.ts` and its call in `src/index.ts`.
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
- **Split and reps.** fresh, 3 reps per task and arm, source automationbench. Tasks from `extensions/pi-shellmode/bench/fresh3.json` (6fc72a8933a03c7b1b1cddc0f36753bc419ecf06dd076023673640c1d16568da): 40 tasks `generate.py pick_fresh_set(n=3)` drew by seed, continuing `pick_fresh()`'s order past the 80 tasks of `freehand.json` and `fresh2.json`, with the same skip of a task whose untouched world already passes. No model run of any arm chose or ordered them, and none ran them before. With 40 tasks, p comes from 50,000 random sign flips. This split counts as a confirm split: a WIN here is a README result.

## Decision

- **Primary statistic.** R = geometric mean over tasks of (median candidate cost / median baseline cost). The p-value is from a two-sided paired sign-flip test on the per-task log ratios: exact for 20 tasks or fewer, otherwise 50,000 random flips.
- **Rule.**
  - WIN if R ≤ 0.90 and p < 0.05.
  - LOSS if R ≥ 1.10 and p < 0.05.
  - Otherwise no difference.
  - The fresh split counts as confirm: a WIN here is a result.
- **Sources.** Primary: automationbench. Guard: none. Left out: swe-rebench, shellbench, terminal-bench, which are not MCP tasks and not in this split; `ab-confirm-sonnet-5-5-footer` runs the first two.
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
- **Expected effect.** Against v1, R between 0.95 and 1.02: MCP results are mostly small, so the footer adds about 15 tokens per call and saves little; the gate should pass. Against Freehand, R near 0.75 to 0.81 as before; the Opus gate is the open question, as v1 failed it in `ab-fresh2-opus-5-5-issue-22` (64 vs 73).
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
