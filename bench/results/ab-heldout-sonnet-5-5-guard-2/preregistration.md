# Pre-registration: ab-heldout-sonnet-5-5-guard-2

- **Question.** On everyday tasks whose context stays small, does installing Palimpsest cost no more than stock Pi and solve no fewer, now that its status line sits inside the last tool result and nothing mentions cost?
- **Why again.** The first guard, `ab-heldout-sonnet-5-5-guard` (ca3e153), was a LOSS.
  - R = 0.852 with p = 0.0009, but the gate failed: candidate 41, baseline 52 solved over 72 pairs, one-sided p = 0.0173.
  - The candidate made no edit in 72 runs. Its median peak prompt was 15,475 tokens against 18,046.
  - SWE-rebench lost most: 15 of 24 against 21 of 24, with a median of 1,918 output tokens a run against 2,840.
  - The agent saw two differences from stock Pi: the prompt section, and a status line Pi sent as user text after every tool result. Anthropic's stop-reason guide says user text after tool results teaches Claude to end its turn. No transcript mentions the status line or its cost, so this cause is inferred, not shown.
- **Tier.** Guard: the held-out tasks in `frozen.json` copied from epsilon, short enough that context rarely grows. Their peak prompts in epsilon's saved sessions had a median of 15K to 23K tokens and never reached 100K.
- **Baseline.** `pi:default`: stock Pi 1.7.0 with no extension and no settings.json.
- **Candidate.** The working tree, packed: the package's files (package.json, src, README.md, CHANGELOG.md) are as at a0b0226; diff: none. Against the first guard's candidate, two changes:
  - Requests carry the status line as the end of the tool result before it, so nothing follows the tool results. `dry` checks this on the wire.
  - The status line drops "$… spent". The prompt section drops "makes each request cheaper" and "cost less", and asks for fewer, larger edits.
- **Model.** claude-sonnet-5-5, Pi 1.7.0 defaults
- **Split and reps.** heldout, 3 reps per task and arm. Tasks from `bench/frozen.json` (295cbc4ccc997748e709d15a6967be85ce1ffa813a8b30611a511fe9507a89ae): 8 each from AutomationBench, ShellBench and SWE-rebench.

## Decision

- **Primary statistic.** R = geometric mean over tasks of (median candidate cost / median baseline cost). The p-value is from a two-sided paired sign-flip test on the per-task log ratios: exact for 20 tasks or fewer, otherwise 50,000 random flips.
- **Rule.**
  - WIN if R ≤ 0.90 and p < 0.05.
  - LOSS if R ≥ 1.10 and p < 0.05.
  - Otherwise no difference.
  - Only a WIN on `heldout` or `long` counts as a result. A dev or long-dev WIN only earns a run on the split it stands for.
- **Solved gate.** Pair each (task, rep) graded in both arms. W counts the pairs only the candidate solved, L the pairs only the baseline solved. Pairs both arms solved or both failed do not count. The gate FAILS when the exact one-sided sign test gives p < 0.05 that the candidate solves fewer, with p the chance that W + L fair coin flips give W or fewer heads. With W + L = 0, p is 1. A WIN that fails the gate is reported as a LOSS.
- **Exclusions and reruns.**
  - The runner reruns limits, watchdog kills and infra errors on its own. After 3 errors a run is given up, then excluded and listed.
  - An agent timeout counts as unsolved, with its cost.
  - A task without a graded run with a recorded cost in both arms drops out of R. Its runs still count in the gate.
  - Nothing else is rerun or dropped.
- **Expected effect.** R between 1.00 and 1.05, no difference, and the gate passes. Palimpsest's prompt section and status lines add tokens to every request, so a small R above 1 is the likely price. An R well below 1 again, with the gate failing, would mean the agent still does less work, and that neither change caused it. The prompt section itself is then the next suspect.
- **Power.** With 24 tasks and the noise floor below, R must fall to about 0.85 or rise to about 1.17 before the test calls it with 80% power, so "no difference" here bounds the overhead only loosely. The gate is a test of "not shown worse", not "shown not worse": over about 72 pairs it misses a 10-point drop in solve rate most of the time.
- **Noise floor.** Sonnet 5.5, from epsilon's A/A run (`bench/results/aa-heldout-sonnet-5-5-20261206` in holybaechu/pi-shellmode, commit f7a2722). Both arms were cb96996, 3 reps, 144 runs. Its arms ran Shellmode, not stock Pi, so the numbers measure rerun noise on these tasks and this model, not stock Pi's own spread.
  - R = 1.062, two-sided p = 0.34.
  - The per-task log ratios have a standard deviation of 0.277, and single tasks ranged from 0.76 to 2.61. SWE-rebench spreads most, with 0.44 against 0.13 for AutomationBench and 0.07 for ShellBench.
  - The gate passed with 52 against 49 solved over 72 pairs, p = 0.79.
  - The same code solved fewer runs later in the run: 55 of 72 among each task's 3 earliest runs, 46 of 72 among its 3 latest. `ab` starts both arms of a rep within minutes of each other, so the gate compares only runs that ran side by side.
- **Secondary, not in the decision.**
  - Each arm's median peak prompt, its Palimpsest edits and undos, and its failed requests. Expected: few or no edits, since these prompts stay near 20K tokens; no undos; no failed requests.
  - Solved per source, and SWE-rebench's median output tokens and agent time per arm. Expected: SWE-rebench within a run or two of the baseline, and the output gap of the first guard gone.
- **Stop rule.** Run every planned run once to a final outcome or give-up. No peeking, no early stop, no added reps.
- **Several baselines.** One baseline.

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
