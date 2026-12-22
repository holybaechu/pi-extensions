# ab-confirm-sonnet-5-5-footer

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (4b7ab0f5861e)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 60 | 16,072 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 60 | 15,596 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 0.903 over 20 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.3032 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.057 |
| 39f287-briarlane-review-note | 0.819 |
| 3b2664-inbox-priya-sorting | 1.081 |
| 446234-fastship-department-charges | 1.072 |
| 507c59-storefront-plugin-deploy | 0.974 |
| 78111f-eastlake-clinic-reply | 1.030 |
| 79115d-make-text-note | 0.926 |
| 7a1d9e-eastvale-board-pivot | 1.027 |
| HKUDS__nanobot-4129 | 0.839 |
| a2439e-marta-outbound-packet | 0.966 |
| apache__hugegraph-3037 | 1.067 |
| b6e11d-calculate-total-shipping-emissions | 0.927 |
| bb5136-ridership-publish-hold | 1.096 |
| e75ffc-patientbilling-cache-owner | 1.118 |
| fallow-rs__fallow-824 | 0.944 |
| harbor-framework__harbor-1764 | 0.868 |
| helidon-io__helidon-11979 | 0.934 |
| kubernetes-sigs__kueue-11619 | 0.173 |
| langchain4j__langchain4j-5315 | 1.332 |
| ueberdosis__tiptap-7896 | 0.779 |

**Gate.** Candidate solved 30, v1 39 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.0059 that the candidate solves fewer: FAIL.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | v1 solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.004 | 0.8823 | 17 | 20 | 0.1875 | PASS |
| swe-rebench | 8 | 0.770 | 0.2422 | 13 | 19 | 0.0156 | FAIL |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 0.922 | 0.942 | $0.1533 | $0.1214 |
| shellbench | 1.007 | 1.028 | $0.1782 | $0.1546 |
| swe-rebench | 0.808 | 0.827 | $0.1208 | $0.0865 |

## Candidate against freehand

**Primary.** R = 1.004 over 20 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.9935 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.984 |
| 39f287-briarlane-review-note | 1.173 |
| 3b2664-inbox-priya-sorting | 1.022 |
| 446234-fastship-department-charges | 1.041 |
| 507c59-storefront-plugin-deploy | 1.103 |
| 78111f-eastlake-clinic-reply | 1.044 |
| 79115d-make-text-note | 1.100 |
| 7a1d9e-eastvale-board-pivot | 1.141 |
| HKUDS__nanobot-4129 | 1.006 |
| a2439e-marta-outbound-packet | 1.027 |
| apache__hugegraph-3037 | 2.013 |
| b6e11d-calculate-total-shipping-emissions | 0.958 |
| bb5136-ridership-publish-hold | 1.022 |
| e75ffc-patientbilling-cache-owner | 1.155 |
| fallow-rs__fallow-824 | 1.020 |
| harbor-framework__harbor-1764 | 1.655 |
| helidon-io__helidon-11979 | 1.063 |
| kubernetes-sigs__kueue-11619 | 0.157 |
| langchain4j__langchain4j-5315 | 0.984 |
| ueberdosis__tiptap-7896 | 0.932 |

**Gate.** Candidate solved 30, freehand 34 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.1719 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | freehand solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.062 | 0.0088 | 17 | 21 | 0.0625 | PASS |
| swe-rebench | 8 | 0.922 | 0.8828 | 13 | 13 | 0.6562 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 1.313 | 0.829 | $0.1533 | $0.1248 |
| shellbench | 1.313 | 1.040 | $0.1782 | $0.1364 |
| swe-rebench | 1.313 | 0.591 | $0.1208 | $0.1061 |
