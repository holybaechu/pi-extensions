# ab-confirm-sonnet-5-5-v2

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (beac8b9ee4d4)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 60 | 15,134 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 60 | 15,053 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 0.977 over 20 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.3821 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.167 |
| 39f287-briarlane-review-note | 1.215 |
| 3b2664-inbox-priya-sorting | 0.882 |
| 446234-fastship-department-charges | 0.873 |
| 507c59-storefront-plugin-deploy | 0.989 |
| 78111f-eastlake-clinic-reply | 0.987 |
| 79115d-make-text-note | 1.104 |
| 7a1d9e-eastvale-board-pivot | 0.847 |
| HKUDS__nanobot-4129 | 0.954 |
| a2439e-marta-outbound-packet | 1.047 |
| apache__hugegraph-3037 | 0.761 |
| b6e11d-calculate-total-shipping-emissions | 1.080 |
| bb5136-ridership-publish-hold | 1.045 |
| e75ffc-patientbilling-cache-owner | 0.997 |
| fallow-rs__fallow-824 | 0.949 |
| harbor-framework__harbor-1764 | 0.941 |
| helidon-io__helidon-11979 | 1.040 |
| kubernetes-sigs__kueue-11619 | 0.896 |
| langchain4j__langchain4j-5315 | 1.025 |
| ueberdosis__tiptap-7896 | 0.868 |

**Gate.** Candidate solved 36, v1 37 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.5000 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | v1 solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.014 | 0.6816 | 19 | 21 | 0.3770 | PASS |
| swe-rebench | 8 | 0.925 | 0.0547 | 17 | 16 | 0.8125 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 1.036 | 0.962 | $0.1319 | $0.1316 |
| shellbench | 1.023 | 1.011 | $0.1571 | $0.1443 |
| swe-rebench | 1.056 | 0.893 | $0.1036 | $0.1148 |

## Candidate against freehand

**Primary.** R = 1.106 over 20 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0336 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.157 |
| 39f287-briarlane-review-note | 1.100 |
| 3b2664-inbox-priya-sorting | 1.041 |
| 446234-fastship-department-charges | 0.956 |
| 507c59-storefront-plugin-deploy | 1.289 |
| 78111f-eastlake-clinic-reply | 1.009 |
| 79115d-make-text-note | 1.041 |
| 7a1d9e-eastvale-board-pivot | 1.001 |
| HKUDS__nanobot-4129 | 0.987 |
| a2439e-marta-outbound-packet | 0.990 |
| apache__hugegraph-3037 | 1.641 |
| b6e11d-calculate-total-shipping-emissions | 1.022 |
| bb5136-ridership-publish-hold | 1.037 |
| e75ffc-patientbilling-cache-owner | 0.964 |
| fallow-rs__fallow-824 | 0.960 |
| harbor-framework__harbor-1764 | 2.074 |
| helidon-io__helidon-11979 | 1.126 |
| kubernetes-sigs__kueue-11619 | 0.804 |
| langchain4j__langchain4j-5315 | 1.086 |
| ueberdosis__tiptap-7896 | 1.352 |

**Gate.** Candidate solved 36, freehand 31 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9408 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | freehand solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.047 | 0.0703 | 19 | 19 | 0.6367 | PASS |
| swe-rebench | 8 | 1.200 | 0.1562 | 17 | 12 | 0.9922 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 1.466 | 0.895 | $0.1319 | $0.1446 |
| shellbench | 1.262 | 1.026 | $0.1571 | $0.1538 |
| swe-rebench | 1.837 | 0.729 | $0.1036 | $0.1300 |
