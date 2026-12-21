# Pre-registration: <experiment name>

Copy this file, fill in every field, and commit it before `ab --yes`. `ab` stores a copy and its hash with the plan.

- **Question.** <one sentence: what the change should do to cost>
- **Tier.** <guard | errands | long>
  - Guard: the held-out tasks in `frozen.json` copied from epsilon, short enough that context rarely grows. Palimpsest should cost no more and solve no fewer.
  - Errands: `side-projects` and `home-admin` in `frozen.json`, one Pi session through 14 requests each, with a check per request. Supporting evidence only: two tasks cannot reach significance, and this tier never counts as a win.
  - Long, retired (see README.md): Terminal-Bench-Science's `long` split, tasks where a calibration run on `pi:default` reached a 100,000-token prompt for $8 or less. Palimpsest should cost less.
- **Baseline.** `pi:default`: stock Pi 1.10.0 with no extension and no settings.json.
- **Candidate.** The working tree, packed: <commit, or tree before the first commit>; diff: <one line per changed file>
- **Model.** <claude-sonnet-5-5 | claude-opus-5-5>, Pi 1.10.0 defaults
- **Split and reps.** <heldout | errands | long>, <3> reps per task and arm. Tasks from `extensions/pi-palimpsest/bench/frozen.json` (<sha256>).
- **Idle.** <none | SEC/EVERY, as `ab --idle` takes it: the wait before every EVERY-th step that continues the session, on a source that resumes one>

## Decision

- **Primary statistic.** R = geometric mean over tasks of (median candidate cost / median baseline cost). The p-value is from a two-sided paired sign-flip test on the per-task log ratios: exact for 20 tasks or fewer, otherwise 50,000 random flips.
- **Rule.**
  - WIN if R ≤ <0.90> and p < <0.05>.
  - LOSS if R ≥ <1.10> and p < <0.05>.
  - Otherwise no difference.
  - Only a WIN on `heldout` or `long` counts as a result. A dev or long-dev WIN only earns a run on the split it stands for.
- **Solved gate.** Pair each (task, rep) graded in both arms. W counts the pairs only the candidate solved, L the pairs only the baseline solved. Pairs both arms solved or both failed do not count. The gate FAILS when the exact one-sided sign test gives p < 0.05 that the candidate solves fewer, with p the chance that W + L fair coin flips give W or fewer heads. With W + L = 0, p is 1. A WIN that fails the gate is reported as a LOSS.
- **Exclusions and reruns.**
  - The runner reruns limits, watchdog kills and infra errors on its own. After 3 errors a run is given up, then excluded and listed.
  - An agent timeout counts as unsolved, with its cost.
  - A task without a graded run with a recorded cost in both arms drops out of R. Its runs still count in the gate.
  - Nothing else is rerun or dropped.
- **Expected effect.** <expected R>
  - Errands: R below 1. Requests that need a large file once leave it behind for Palimpsest to drop.
  - Guard: R near 1 and the gate passes. Palimpsest's prompt section and status lines add tokens to every request, and an edit costs a cache rewrite, so a small R above 1 is the likely price.
  - Long: R below 1. Dropping old tool results shrinks every later prompt.
- **Noise floor.**
  - Guard: Sonnet 5.5, from epsilon's A/A run (`bench/results/aa-heldout-sonnet-5-5-20261206` in holybaechu/pi-shellmode, commit f7a2722). Both arms were cb96996, 3 reps, 144 runs. Its arms ran Shellmode, not stock Pi, so the numbers measure rerun noise on these tasks and this model, not stock Pi's own spread. Another model needs its own A/A.
    - R = 1.062, two-sided p = 0.34.
    - The per-task log ratios have a standard deviation of 0.277, and single tasks ranged from 0.76 to 2.61. SWE-rebench spreads most, with 0.44 against 0.13 for AutomationBench and 0.07 for ShellBench.
    - The gate passed with 52 against 49 solved over 72 pairs, p = 0.79.
    - The same code solved fewer runs later in the run: 55 of 72 among each task's 3 earliest runs, 46 of 72 among its 3 latest. `ab` starts both arms of a rep within minutes of each other, so the gate compares only runs that ran side by side.
  - Errands: from earlier errands A/Bs on the same model, how far each task's runs spread around their mean cost, per arm: <spread>. On Sonnet 5.5 without gaps, 6% for stock Pi and 10% to 12% for Palimpsest.
  - Long: from the calibration reps on `pi:default`. For each frozen long task with two or more reps, the log ratio of two reps' costs: <standard deviation and range>.
- **Secondary, not in the decision.** Each arm's median peak prompt, its Palimpsest edits and undos, `rewritten after edits` against the cache reads saved, and its failed requests. On the long tier, the handoff note: ok, missing or malformed per run. The note's request comes once, before the task, in both arms. A candidate with more missing or malformed notes than the baseline dropped something it was told to keep. <what you expect>
- **Stop rule.** Run every planned run once to a final outcome or give-up. No peeking, no early stop, no added reps.
- **Several baselines.** The rule and the gate apply to the candidate against each baseline separately.

## Judge

Fixed on 2026-12-05 for every experiment, from epsilon's calibrations named in `frozen.json`. Only ShellBench tasks are judged.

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
