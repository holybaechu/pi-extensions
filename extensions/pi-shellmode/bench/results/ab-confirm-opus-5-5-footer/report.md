# ab-confirm-opus-5-5-footer

ab on claude-opus-5-5; judge claude-sonnet-5-5; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (4b7ab0f5861e)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 60 | 25,959 | 0 | 0 | 0 | 1 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 59 | 27,877 | 0 | 0 | 0 | 1 | - |

## Candidate against v1

**Primary.** R = 1.070 over 20 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.0340 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.823 |
| 39f287-briarlane-review-note | 0.973 |
| 3b2664-inbox-priya-sorting | 1.113 |
| 446234-fastship-department-charges | 1.086 |
| 507c59-storefront-plugin-deploy | 1.027 |
| 78111f-eastlake-clinic-reply | 1.145 |
| 79115d-make-text-note | 0.953 |
| 7a1d9e-eastvale-board-pivot | 1.013 |
| HKUDS__nanobot-4129 | 1.091 |
| a2439e-marta-outbound-packet | 1.133 |
| apache__hugegraph-3037 | 1.080 |
| b6e11d-calculate-total-shipping-emissions | 1.033 |
| bb5136-ridership-publish-hold | 0.917 |
| e75ffc-patientbilling-cache-owner | 1.003 |
| fallow-rs__fallow-824 | 0.949 |
| harbor-framework__harbor-1764 | 1.094 |
| helidon-io__helidon-11979 | 1.144 |
| kubernetes-sigs__kueue-11619 | 1.089 |
| langchain4j__langchain4j-5315 | 1.576 |
| ueberdosis__tiptap-7896 | 1.377 |

**Gate.** Candidate solved 43, v1 44 over 58 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.5000 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | v1 solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.014 | 0.6245 | 25 | 27 | 0.3438 | PASS |
| swe-rebench | 8 | 1.161 | 0.0156 | 18 | 17 | 0.8750 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 1.076 | 1.114 | $0.4312 | $0.4143 |
| shellbench | 1.068 | 1.093 | $0.3839 | $0.3628 |
| swe-rebench | 1.087 | 1.148 | $0.4969 | $0.4992 |

## Candidate against freehand

**Primary.** R = 1.186 over 20 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0000 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.508 |
| 39f287-briarlane-review-note | 1.015 |
| 3b2664-inbox-priya-sorting | 1.116 |
| 446234-fastship-department-charges | 1.287 |
| 507c59-storefront-plugin-deploy | 1.100 |
| 78111f-eastlake-clinic-reply | 1.345 |
| 79115d-make-text-note | 1.112 |
| 7a1d9e-eastvale-board-pivot | 1.186 |
| HKUDS__nanobot-4129 | 1.845 |
| a2439e-marta-outbound-packet | 1.155 |
| apache__hugegraph-3037 | 0.956 |
| b6e11d-calculate-total-shipping-emissions | 1.061 |
| bb5136-ridership-publish-hold | 1.102 |
| e75ffc-patientbilling-cache-owner | 1.000 |
| fallow-rs__fallow-824 | 1.198 |
| harbor-framework__harbor-1764 | 1.178 |
| helidon-io__helidon-11979 | 1.133 |
| kubernetes-sigs__kueue-11619 | 0.951 |
| langchain4j__langchain4j-5315 | 1.455 |
| ueberdosis__tiptap-7896 | 1.334 |

**Gate.** Candidate solved 43, freehand 45 over 58 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.3953 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | freehand solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.158 | 0.0005 | 25 | 24 | 0.7461 | PASS |
| swe-rebench | 8 | 1.229 | 0.0312 | 18 | 21 | 0.1875 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 1.045 | 1.053 | $0.4312 | $0.3549 |
| shellbench | 0.935 | 1.100 | $0.3839 | $0.3454 |
| swe-rebench | 1.235 | 0.987 | $0.4969 | $0.3667 |

**Excluded** (no final outcome):
- 127933-radnor-portal-handoff candidate rep 3: errored, AgentSetupTimeoutError: Agent setup timed out after 360.0 seconds
- 39f287-briarlane-review-note candidate rep 3: errored, RewardFileNotFoundError: No reward file found at ./extensions/pi-shellmode/bench/runs/ab-confirm-opus-5-5-footer/attempts/shellbench-39f287-briarlane-review-note-candidate-r3-claude-opus-5-5/3/job/39f287-briarlane-review-note__QYaTrXt/verifier/reward.txt or /ho

## Note

Two candidate runs, `127933-radnor-portal-handoff` and `39f287-briarlane-review-note` rep 3, errored three times between 01:47 and 02:08 KST on 2026-12-22 (agent setup timeouts after 360 s, and a missing reward file), so the runner gave them up and the report excludes them, as the preregistration says. The host did not suspend during the run.
