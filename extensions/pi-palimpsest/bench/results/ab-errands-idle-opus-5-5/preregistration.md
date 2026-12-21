# Pre-registration: ab-errands-idle-opus-5-5

- **Question.** In a personal agent's session of 14 unrelated requests, where the user is sometimes away longer than the prompt cache lives, does Palimpsest 0.2.0 cost no more than stock Pi on Opus 5.5, with its edits paying for the cache they make the next request write again, and the same work done?
- **Why.** In 46 local sessions on Opus 5.5, Palimpsest 0.1.1's edits wrote $18.78 of cache again to save $6.63 in reads (`bench/replay.ts`). Most of the loss came from edits that started where the cache entry had expired, often after the user had been away. 0.2.0 sends the request note only when the edit pays for that rewrite. The earlier errands A/B (`ab-errands-sonnet-5-5`) ran its 14 steps back to back, so its cache never expired; this one makes it expire.
- **Tier.** Errands: `side-projects` and `home-admin` in `frozen.json`, one Pi session through 14 requests each, with a check per request. Supporting evidence only: two tasks cannot reach significance, and this tier never counts as a win.
- **Baseline.** `pi:default`: stock Pi 1.10.0 with no extension and no settings.json.
- **Candidate.** The working tree at main after this pre-registration merges, packed. Its package files are Palimpsest 0.2.0's, as released from 298bd40: the request note only when the edit pays (`src/note.ts`), with its saving, rewrite and break-even.
- **Model.** claude-opus-5-5, Pi 1.10.0 defaults (thinking medium).
- **Split and reps.** errands, 3 reps per task and arm, 12 runs. Tasks from `extensions/pi-palimpsest/bench/frozen.json` (a4d45a5a34451a8093cf5584d2867b513959b89f739f42675a2e2562c1d80ca8): side-projects (sha256:12bd894ff…), home-admin (sha256:6a14c6288…).
- **Idle.** 360/3: 6 minutes, past Anthropic's 5-minute cache, before steps 4, 7, 10 and 13, so 4 of the 13 later requests find the cache cold, near the share of edits at a cold request in the local sessions (26 of 113).

## Decision

- **Primary statistic.** R = geometric mean over the 2 tasks of (median candidate cost / median baseline cost), with each task's ratio reported too. The sign-flip p-value is reported, and with 2 tasks it cannot fall below 0.5.
- **Rule.** Descriptive. The tier SUPPORTS Palimpsest 0.2.0, and releasing it as 1.0.0, when all of these hold:
  1. Both task ratios are at most 1.00.
  2. The edits pay over the candidate's 6 runs: its `rewritten after edits` tokens at $4.80 per million (Opus's cache write less its read) cost less than the cache reads it saved, the baseline's total `cache_read_tokens` less the candidate's, at $0.20 per million. With no edits, both are 0 and this holds.
  3. On each task, the candidate's mean step reward over its 3 runs is within 0.05 of the baseline's, or above it.
  If any fails, the tier does not support it, and the report names which one. Neither outcome counts as a win or a loss.
- **Exclusions and reruns.**
  - The runner reruns limits, watchdog kills and infra errors on its own. After 3 errors a run is given up, then excluded and listed.
  - A step's agent timeout counts as a failed step, with its cost.
  - A task without a graded run with a recorded cost in both arms drops out of R.
  - Nothing else is rerun or dropped.
- **Expected effect.** Task ratios of 0.75 to 0.95, R near 0.85, and the tier supports 0.2.0.
  - Opus 5.5's prices are twice Sonnet 5.5's on every count, so the Sonnet A/B's runs scale to about $1.55 for stock Pi and $1.35 for Palimpsest without gaps.
  - Each cold step makes both arms write their whole context again. Stock Pi's context is near 25,000, 50,000, 75,000 and 100,000 tokens at the 4 cold steps, about $1.25 more a run; Palimpsest's is smaller where it has edited, so the gaps cost it less. About $2.80 and $2.10 a run.
  - 0.2.0 sends fewer notes than 0.1.1, so expect fewer edits than the Sonnet A/B's 48 over 6 runs, and fewer still right after a cold step, where the rewrite is the whole context.
- **Noise floor.** No Opus run of these tasks exists. In the Sonnet A/B, per task and arm, the 3 runs' costs spread 6% for stock Pi and 10% to 12% for Palimpsest around their mean. A task ratio near 1.00 is within that noise.
- **Secondary, not in the decision.**
  - Per arm: median peak prompt, cache reads and writes, output tokens and turns, edits, undos, `rewritten after edits`, failed requests.
  - Per step: solved in each arm.
  - Expected: no undos and no failed requests. `lisbon` on home-admin failed in some stock runs on Sonnet.
- **Stop rule.** Run every planned run once to a final outcome or give-up. No peeking, no early stop, no added reps.
- **Several baselines.** One baseline.
- **Cost.** About $30 in all, $25 to $45, from the estimate above. Each run takes about 24 minutes more for its waits.

## Judge

Errands steps are graded by their own checks. No judge runs.

We compare per-task medians as log ratios, not round means or raw dollar differences.
