# ab-confirm-opus-5-5-issue-22

ab on claude-opus-5-5; judge claude-sonnet-5-5; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (32357b2f63f4)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 60 | 29,340 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 60 | 30,248 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 1.030 over 20 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.3988 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.930 |
| 39f287-briarlane-review-note | 1.063 |
| 3b2664-inbox-priya-sorting | 0.941 |
| 446234-fastship-department-charges | 1.102 |
| 507c59-storefront-plugin-deploy | 1.090 |
| 78111f-eastlake-clinic-reply | 0.985 |
| 79115d-make-text-note | 0.969 |
| 7a1d9e-eastvale-board-pivot | 1.121 |
| HKUDS__nanobot-4129 | 1.660 |
| a2439e-marta-outbound-packet | 1.006 |
| apache__hugegraph-3037 | 0.873 |
| b6e11d-calculate-total-shipping-emissions | 1.049 |
| bb5136-ridership-publish-hold | 0.993 |
| e75ffc-patientbilling-cache-owner | 1.072 |
| fallow-rs__fallow-824 | 1.056 |
| harbor-framework__harbor-1764 | 0.976 |
| helidon-io__helidon-11979 | 0.906 |
| kubernetes-sigs__kueue-11619 | 0.994 |
| langchain4j__langchain4j-5315 | 0.973 |
| ueberdosis__tiptap-7896 | 1.021 |

**Gate.** Candidate solved 49, v1 52 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.2539 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | v1 solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.025 | 0.2021 | 29 | 30 | 0.5000 | PASS |
| swe-rebench | 8 | 1.037 | 0.8672 | 20 | 22 | 0.2500 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 0.960 | 1.069 | $0.3995 | $0.3844 |
| shellbench | 1.038 | 1.115 | $0.3698 | $0.3539 |
| swe-rebench | 0.854 | 1.004 | $0.4426 | $0.4260 |

## Candidate against freehand

**Primary.** R = 1.165 over 20 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0005 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.694 |
| 39f287-briarlane-review-note | 1.550 |
| 3b2664-inbox-priya-sorting | 1.143 |
| 446234-fastship-department-charges | 1.133 |
| 507c59-storefront-plugin-deploy | 1.159 |
| 78111f-eastlake-clinic-reply | 1.102 |
| 79115d-make-text-note | 1.063 |
| 7a1d9e-eastvale-board-pivot | 1.060 |
| HKUDS__nanobot-4129 | 1.371 |
| a2439e-marta-outbound-packet | 1.110 |
| apache__hugegraph-3037 | 1.327 |
| b6e11d-calculate-total-shipping-emissions | 0.983 |
| bb5136-ridership-publish-hold | 1.199 |
| e75ffc-patientbilling-cache-owner | 1.200 |
| fallow-rs__fallow-824 | 1.359 |
| harbor-framework__harbor-1764 | 1.181 |
| helidon-io__helidon-11979 | 0.979 |
| kubernetes-sigs__kueue-11619 | 0.800 |
| langchain4j__langchain4j-5315 | 1.023 |
| ueberdosis__tiptap-7896 | 1.184 |

**Gate.** Candidate solved 49, freehand 47 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.8062 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | freehand solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.185 | 0.0010 | 29 | 29 | 0.6562 | PASS |
| swe-rebench | 8 | 1.136 | 0.1094 | 20 | 18 | 0.8906 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 1.057 | 1.012 | $0.3995 | $0.3643 |
| shellbench | 1.073 | 1.114 | $0.3698 | $0.3158 |
| swe-rebench | 1.032 | 0.877 | $0.4426 | $0.4425 |

## Deviation

The host suspended from 19:02 to 20:08 KST on 2026-12-21 (lid closed; `journalctl` shows `systemd-logind: Suspending...`). The three r3 runs of `swe-rebench:apache__hugegraph-3037`, one per arm, were in flight. Each had worked 11 to 13 minutes, and Harbor recorded them as `AgentTimeoutError` when the host woke. The preregistration counts an agent timeout as unsolved and reruns infra errors, so these were reclassified by hand as an infra error and rerun as attempt 2 (all three solved). The first attempts stay in the ledger with the reason. No other run of the four #22 experiments was in flight during the suspend.
