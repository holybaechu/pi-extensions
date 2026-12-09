# Pre-registration: ab-errands-sonnet-5-5

- **Question.** In a personal agent's session of 14 unrelated requests, does installing Palimpsest cost less than stock Pi, with the same work done, now that a note after each new request names the largest earlier messages, and the request after an edit reads the cache up to the edit?
- **Tier.** Errands: `side-projects` and `home-admin` in `frozen.json`, one Pi session through 14 requests each, with a check per request. Supporting evidence only: two tasks cannot reach significance, and this tier never counts as a win.
- **How the candidate was chosen.** These two tasks were the development set of the edit-rate loop that produced it (`editrate-*` in `bench/runs`, one run per task and variant):
  - Without the note, Palimpsest made 0 edits in 6 runs: no change, a rule in the prompt section, and the status line naming the largest messages.
  - With the note (10a1e15), it edited in 4 of 4 runs, 6 to 8 edits a run, and removed 25,000 to 50,000 tokens.
  - The cache breakpoint (1b694e8) cut the rewrite an edit causes from 10,200 to 5,800 tokens per edit, over 27 and 23 edits. No edit rewrote more than 15,000 tokens it could have read, against 6 of 27 before.
  - So this A/B is not out of sample. The held-out tasks, Terminal-Bench-Science and the guard tier, were never run on these variants.
- **Baseline.** `pi:default`: stock Pi 1.7.0 with no extension and no settings.json.
- **Candidate.** The working tree, packed: the package's files (package.json, src, README.md, CHANGELOG.md) as at ddbf72d. Against the second guard's candidate (a0b0226), two behavior changes:
  - `src/index.ts`: when a new user request arrives and an earlier message reaches 1,000 tokens, a note follows the request with the file's path and the 3 largest earlier messages, and asks the agent to remove what the request does not need. The prompt section gains one sentence about it.
  - `src/cache.ts`: in the first request after an edit, a cache breakpoint on the last block before the first changed message where an earlier request ended. Under the bench's subscription token, Pi's marker on Claude Code's identity block moves there, so a request never has more than 4.
- **Model.** claude-sonnet-5-5, Pi 1.7.0 defaults.
- **Split and reps.** errands, 3 reps per task and arm, 12 runs. Tasks from `bench/frozen.json` (3121b37dac75f34736959aac199abdb5b7e91da8a8b92ec46a6d34244dd7a972): side-projects (sha256:12bd894ff…), home-admin (sha256:6a14c6288…).

## Decision

- **Primary statistic.** R = geometric mean over the 2 tasks of (median candidate cost / median baseline cost), with each task's ratio reported too. The sign-flip p-value is reported, and with 2 tasks it cannot fall below 0.5.
- **Rule.** Descriptive. The tier SUPPORTS Palimpsest when all of these hold:
  - Both task ratios are below 0.90.
  - The candidate edits in at least 4 of its 6 runs.
  - On each task, the candidate's mean step reward over its 3 runs is within 0.05 of the baseline's, or above it.
  If any fails, the tier does not support it, and the report names which one. Neither outcome counts as a win or a loss.
- **Exclusions and reruns.**
  - The runner reruns limits, watchdog kills and infra errors on its own. After 3 errors a run is given up, then excluded and listed.
  - A step's agent timeout counts as a failed step, with its cost.
  - A task without a graded run with a recorded cost in both arms drops out of R.
  - Nothing else is rerun or dropped.
- **Expected effect.** Task ratios near 0.80 to 0.85, R near 0.83, and the tier supports Palimpsest.
  - With the note and the breakpoint, the 4 calibration runs cost $0.69 and $0.70 on home-admin and $0.63 twice on side-projects. One home-admin run made only 1 edit.
  - Palimpsest runs with no edit cost $0.82 to $0.92 on home-admin and $0.74 to $0.79 on side-projects, over 3 runs each.
  - Stock Pi should cost about what Palimpsest costs with no edit. Palimpsest's prompt section, status lines and notes add a few thousand tokens to a session, read from the cache: about 2 cents a run.
  - Cache reads fall by about 60% with edits. The writes an edit causes take back part of that.
- **Noise floor.** No stock Pi run of these tasks exists yet. The 6 Palimpsest runs with no edit stand in for rerun noise: per task, costs spread 6% on home-admin and 3% on side-projects around their mean. Medians of 3 runs narrow that further. A task ratio below 0.90 is then several times the noise, but two tasks cannot show it holds beyond them.
- **Secondary, not in the decision.**
  - Per arm: median peak prompt, cache reads and writes, output tokens and turns.
  - Per candidate run: edits, undos, tokens removed, wasted rewrite per edit (`.audit/wasted.py`'s estimate), and failed requests.
  - Per step: solved in each arm.
  - Expected: candidate peak prompts near 45,000 against near 110,000. No undos, no failed requests. `lisbon` on home-admin fails in some runs of both arms: Sonnet put an unbooked town in the itinerary in 3 of 7 Palimpsest runs, one of them with no edits.
- **Stop rule.** Run every planned run once to a final outcome or give-up. No peeking, no early stop, no added reps.
- **Several baselines.** One baseline.

## Judge

Errands steps are graded by their own checks. No judge runs.

We compare per-task medians as log ratios, not round means or raw dollar differences.
