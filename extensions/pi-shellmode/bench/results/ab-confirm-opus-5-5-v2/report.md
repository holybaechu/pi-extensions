# ab-confirm-opus-5-5-v2

ab on claude-opus-5-5; judge claude-sonnet-5-5; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (beac8b9ee4d4)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 60 | 29,092 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 60 | 29,708 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 0.965 over 20 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.2075 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.881 |
| 39f287-briarlane-review-note | 0.973 |
| 3b2664-inbox-priya-sorting | 0.967 |
| 446234-fastship-department-charges | 1.104 |
| 507c59-storefront-plugin-deploy | 1.030 |
| 78111f-eastlake-clinic-reply | 1.067 |
| 79115d-make-text-note | 0.993 |
| 7a1d9e-eastvale-board-pivot | 0.919 |
| HKUDS__nanobot-4129 | 0.661 |
| a2439e-marta-outbound-packet | 0.996 |
| apache__hugegraph-3037 | 0.973 |
| b6e11d-calculate-total-shipping-emissions | 1.002 |
| bb5136-ridership-publish-hold | 1.016 |
| e75ffc-patientbilling-cache-owner | 0.874 |
| fallow-rs__fallow-824 | 0.982 |
| harbor-framework__harbor-1764 | 1.127 |
| helidon-io__helidon-11979 | 1.088 |
| kubernetes-sigs__kueue-11619 | 1.017 |
| langchain4j__langchain4j-5315 | 0.935 |
| ueberdosis__tiptap-7896 | 0.815 |

**Gate.** Candidate solved 45, v1 46 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.5000 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | v1 solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 0.983 | 0.4146 | 28 | 28 | 0.6562 | PASS |
| swe-rebench | 8 | 0.938 | 0.3672 | 17 | 18 | 0.5000 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 0.971 | 0.957 | $0.4271 | $0.4244 |
| shellbench | 0.986 | 0.957 | $0.3683 | $0.3726 |
| swe-rebench | 0.948 | 0.957 | $0.5238 | $0.5051 |

## Candidate against freehand

**Primary.** R = 1.100 over 20 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0035 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.370 |
| 39f287-briarlane-review-note | 1.012 |
| 3b2664-inbox-priya-sorting | 1.177 |
| 446234-fastship-department-charges | 1.229 |
| 507c59-storefront-plugin-deploy | 1.105 |
| 78111f-eastlake-clinic-reply | 1.222 |
| 79115d-make-text-note | 1.097 |
| 7a1d9e-eastvale-board-pivot | 1.076 |
| HKUDS__nanobot-4129 | 1.257 |
| a2439e-marta-outbound-packet | 1.121 |
| apache__hugegraph-3037 | 1.323 |
| b6e11d-calculate-total-shipping-emissions | 0.974 |
| bb5136-ridership-publish-hold | 1.127 |
| e75ffc-patientbilling-cache-owner | 1.018 |
| fallow-rs__fallow-824 | 1.174 |
| harbor-framework__harbor-1764 | 1.110 |
| helidon-io__helidon-11979 | 0.960 |
| kubernetes-sigs__kueue-11619 | 0.902 |
| langchain4j__langchain4j-5315 | 0.838 |
| ueberdosis__tiptap-7896 | 1.061 |

**Gate.** Candidate solved 45, freehand 50 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.1509 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | freehand solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.123 | 0.0020 | 28 | 29 | 0.5000 | PASS |
| swe-rebench | 8 | 1.066 | 0.2812 | 17 | 21 | 0.1094 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 0.919 | 0.917 | $0.4271 | $0.3399 |
| shellbench | 0.885 | 0.995 | $0.3683 | $0.3080 |
| swe-rebench | 0.972 | 0.811 | $0.5238 | $0.3838 |
