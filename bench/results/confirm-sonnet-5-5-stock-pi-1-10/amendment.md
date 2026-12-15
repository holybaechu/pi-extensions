# Amendment to the pre-registration, 2026-12-15 16:17 KST

Written during the runs, after about 140 of the 600 had finished, without looking at any arm's cost or solved count. It corrects what `preregistration.md` says about the candidate. The plan, the rule, the gate and the runs are unchanged.

- **The candidate has one more change.** `preregistration.md` names the candidate 4a9342e and lists only the Pi 1.10 fixes as what changed in Shellmode. 4a9342e also holds 7250694 and 545b14f (2026-12-15 13:52 and 13:55), committed on the branch while the dry run ran. Together they add one sentence to the bash and powershell descriptions, after Pi's "in the current working directory.": "Each call starts there in a new shell, so a `cd` lasts only for its call." Every task in every source sees it in the candidate arm. No baseline arm has it.
- **The first request sizes were measured before it.** The dry run's candidate jobs packed the working tree at 13:45, before those commits. A dry run at 0d4b05d, whose `src/` is 4a9342e's, gives the candidate's first request, system prompt plus tools JSON, as 74 chars longer on each task. The baselines are unchanged.

  | task | Shellmode (registered) | Shellmode (4a9342e) |
  |---|---|---|
  | swe-rebench:HKUDS__nanobot-4129 | 8,365 | 8,439 |
  | shellbench:79115d-make-text-note | 2,869 | 2,943 |
  | automationbench:finance-4066 | 3,179 | 3,253 |

  All its jobs PASS (default and candidate on the three tasks, and the judge).
- **The harness changed during the runs.** 0d4b05d (14:44) reruns a run that its token's refresh revoked, instead of halting the queue. That carries out what the Token field registered: such a failure is an infra error and is rerun. The Opus E1 queue halted once on it at 14:40, with 3 runs refused, and both queues were restarted on 0d4b05d. Sonnet E1's 3 runs then in flight were stopped and run again.
- **What the result is about.** The candidate is Shellmode with the Pi 1.10 fixes and the new-shell sentence. A README claim names it so.
