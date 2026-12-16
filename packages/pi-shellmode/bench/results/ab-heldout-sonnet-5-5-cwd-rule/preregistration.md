# Pre-registration: ab-heldout-sonnet-5-5-cwd-rule

- **Question.** Does adding the rule "Never begin a bash command with a `cd` to the current working directory: every call already starts there." to the system prompt, on top of the v5 description, cost no more and solve no fewer than main?
- **Why.** `ab-heldout-sonnet-5-5-cwd-v5` (v5 against main) found no difference (R = 0.967, p = 0.86, gate passed), but ShellBench still opened 24 of 24 runs with `cd /app`. In probe-cd-guideline (4 non-held-out ShellBench tasks, 3 reps), the rule cut that to 8 of 12 against v5's 12 of 12.
- **Harm check only, at 1 rep.** This candidate is v5 plus one line in `<rules>`. One rep per task finds a broken prompt or a large rise in cost or fall in solves, not a change of a few percent. If R ≥ 1.05 or the gate p < 0.20, the run is extended to 3 reps (`ab` again with `--reps 3` under a new name and this file) before any decision. Otherwise the rule ships.
- **Baseline.** `e4ad65d` = e4ad65dba0636d1f3a49581430fbc781c1d259a0
- **Candidate.** 81aa53e8b087a689006f092ef0cb4ea141fd9cb4 (the working tree, packed); diff against main:
  - src/index.ts: reads the session's directory in `before_agent_start` and passes it to `describeCwd`; each shell adds the rule to its `promptGuidelines`.
  - src/transport.ts: `describeNewShell` becomes `describeCwd`, which names the directory and forbids a leading `cd` to it.
  - CHANGELOG.md, test/*: the new wording and a test of the rule.
- **Model.** claude-sonnet-5-5, Pi 1.10.0 defaults
- **Split and reps.** heldout, 1 rep per task and arm. Tasks from `packages/pi-shellmode/bench/frozen.json` (e3ef0deb7ad33b3d89962f7620229a99e7cb08fce96445b9673370a12a123af3).
- **Secondary, not part of the rule.** From each run's Pi session: runs and bash calls that begin with a `cd` to the session's directory, per arm and source.

## Decision

- **Primary statistic.** R = geometric mean over tasks of (median candidate cost / median baseline cost). The p-value is from a two-sided paired sign-flip test on the per-task log ratios: exact for 20 tasks or fewer, otherwise 50,000 random flips.
- **Rule.**
  - WIN if R ≤ 0.90 and p < 0.05.
  - LOSS if R ≥ 1.10 and p < 0.05.
  - Otherwise no difference.
  - Only a held-out WIN counts as a result. A dev WIN only earns a held-out run.
- **Sources.** Primary: all. Guard: none. Left out: none. Every task sees the shell description.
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
- **Expected effect.** R = 1.00. The description is about the length of main's; each `cd` it prevents saves about 11 output tokens.
- **Noise floor.** Held-out on Sonnet 5.5, from the A/A run in `packages/pi-shellmode/bench/tests/fixtures/reports/aa-heldout-sonnet-5-5-20261206`: both arms cb96996, 3 reps, 144 runs. Another split or model needs its own A/A.
  - R = 1.062, two-sided p = 0.34.
  - The per-task log ratios have a standard deviation of 0.277, and single tasks ranged from 0.76 to 2.61. SWE-rebench spreads most, with 0.44 against 0.13 for AutomationBench and 0.07 for ShellBench.
  - The gate passed with 52 against 49 solved over 72 pairs, p = 0.79.
  - The same code solved fewer runs later in the run: 55 of 72 among each task's 3 earliest runs, 46 of 72 among its 3 latest. `ab` starts both arms of a rep within minutes of each other, so the gate compares only runs that ran side by side.
  - A per-source rule needs each source's own noise figure, from the report's By source table of an A/A on the same model. Here, per source over 8 tasks: AutomationBench R = 0.932, p = 0.15; ShellBench R = 1.070, p = 0.023; SWE-rebench R = 1.201, p = 0.35. Every gate passed.
- **Stop rule.** Run every planned run once to a final outcome or give-up. No peeking, no early stop, no added reps.
- **Several baselines.** The rule and the gate apply to the candidate against each baseline separately.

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
