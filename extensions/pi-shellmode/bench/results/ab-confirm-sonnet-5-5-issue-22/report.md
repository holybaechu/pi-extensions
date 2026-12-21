# ab-confirm-sonnet-5-5-issue-22

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (32357b2f63f4)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 60 | 16,309 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 60 | 15,650 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 0.980 over 20 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.5569 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.430 |
| 39f287-briarlane-review-note | 0.705 |
| 3b2664-inbox-priya-sorting | 0.937 |
| 446234-fastship-department-charges | 1.072 |
| 507c59-storefront-plugin-deploy | 0.977 |
| 78111f-eastlake-clinic-reply | 0.913 |
| 79115d-make-text-note | 0.917 |
| 7a1d9e-eastvale-board-pivot | 1.000 |
| HKUDS__nanobot-4129 | 0.952 |
| a2439e-marta-outbound-packet | 1.085 |
| apache__hugegraph-3037 | 0.868 |
| b6e11d-calculate-total-shipping-emissions | 1.045 |
| bb5136-ridership-publish-hold | 0.907 |
| e75ffc-patientbilling-cache-owner | 1.067 |
| fallow-rs__fallow-824 | 0.917 |
| harbor-framework__harbor-1764 | 0.936 |
| helidon-io__helidon-11979 | 0.884 |
| kubernetes-sigs__kueue-11619 | 1.290 |
| langchain4j__langchain4j-5315 | 0.894 |
| ueberdosis__tiptap-7896 | 1.018 |

**Gate.** Candidate solved 38, v1 37 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.6762 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | v1 solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 0.992 | 0.8403 | 19 | 21 | 0.3953 | PASS |
| swe-rebench | 8 | 0.962 | 0.4375 | 19 | 16 | 0.9688 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 1.054 | 1.043 | $0.1289 | $0.1342 |
| shellbench | 1.021 | 1.079 | $0.1613 | $0.1481 |
| swe-rebench | 1.105 | 0.991 | $0.0965 | $0.1160 |

## Candidate against freehand

**Primary.** R = 1.156 over 20 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0008 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.273 |
| 39f287-briarlane-review-note | 1.061 |
| 3b2664-inbox-priya-sorting | 1.013 |
| 446234-fastship-department-charges | 1.141 |
| 507c59-storefront-plugin-deploy | 1.406 |
| 78111f-eastlake-clinic-reply | 0.986 |
| 79115d-make-text-note | 1.080 |
| 7a1d9e-eastvale-board-pivot | 1.115 |
| HKUDS__nanobot-4129 | 1.080 |
| a2439e-marta-outbound-packet | 1.023 |
| apache__hugegraph-3037 | 1.755 |
| b6e11d-calculate-total-shipping-emissions | 1.091 |
| bb5136-ridership-publish-hold | 1.035 |
| e75ffc-patientbilling-cache-owner | 1.095 |
| fallow-rs__fallow-824 | 0.844 |
| harbor-framework__harbor-1764 | 2.132 |
| helidon-io__helidon-11979 | 1.049 |
| kubernetes-sigs__kueue-11619 | 1.093 |
| langchain4j__langchain4j-5315 | 1.035 |
| ueberdosis__tiptap-7896 | 1.352 |

**Gate.** Candidate solved 38, freehand 33 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9165 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | freehand solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.105 | 0.0015 | 19 | 21 | 0.3872 | PASS |
| swe-rebench | 8 | 1.237 | 0.1016 | 19 | 12 | 1.0000 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 1.452 | 0.936 | $0.1289 | $0.1280 |
| shellbench | 1.321 | 1.122 | $0.1613 | $0.1331 |
| swe-rebench | 1.673 | 0.714 | $0.0965 | $0.1189 |
