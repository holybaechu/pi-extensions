# ab-confirm-sonnet-5-5-code-freehand

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; arms: freehand = freehand (3a712af82a5a), default = pi:default, codemode = pi:codemode, candidate = worktree (18f930c33f7c)

| arm | runs | median peak prompt | edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|
| freehand | 0 | - | 0 | 0 | 0 | - |
| default | 60 | 16,586 | 0 | 0 | 0 | - |
| codemode | 60 | 18,240 | 0 | 0 | 1 | - |
| candidate | 60 | 15,432 | 0 | 0 | 0 | - |

## Candidate against freehand

**Primary.** R = 1.115 over 20 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0931 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.106 |
| 39f287-briarlane-review-note | 1.254 |
| 3b2664-inbox-priya-sorting | 0.903 |
| 446234-fastship-department-charges | 0.996 |
| 507c59-storefront-plugin-deploy | 1.256 |
| 78111f-eastlake-clinic-reply | 1.100 |
| 79115d-make-text-note | 1.371 |
| 7a1d9e-eastvale-board-pivot | 1.098 |
| HKUDS__nanobot-4129 | 0.935 |
| a2439e-marta-outbound-packet | 0.976 |
| apache__hugegraph-3037 | 2.341 |
| b6e11d-calculate-total-shipping-emissions | 1.021 |
| bb5136-ridership-publish-hold | 1.087 |
| e75ffc-patientbilling-cache-owner | 0.860 |
| fallow-rs__fallow-824 | 0.738 |
| harbor-framework__harbor-1764 | 2.103 |
| helidon-io__helidon-11979 | 1.015 |
| kubernetes-sigs__kueue-11619 | 1.143 |
| langchain4j__langchain4j-5315 | 0.903 |
| ueberdosis__tiptap-7896 | 1.023 |

**Gate.** Candidate solved 36, freehand 31 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9165 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | freehand solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 1.076 | 0.0928 | 18 | 18 | 0.6230 | PASS |
| swe-rebench | 8 | 1.175 | 0.3750 | 18 | 13 | 0.9805 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 1.392 | 0.866 | $0.1353 | $0.1386 |
| shellbench | 1.243 | 1.026 | $0.1703 | $0.1573 |
| swe-rebench | 1.651 | 0.672 | $0.1004 | $0.1128 |

## Candidate against default

**Primary.** R = 0.975 over 20 tasks (geomean of median candidate / median default cost), two-sided sign-flip p = 0.3440 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.875 |
| 39f287-briarlane-review-note | 0.926 |
| 3b2664-inbox-priya-sorting | 0.872 |
| 446234-fastship-department-charges | 0.912 |
| 507c59-storefront-plugin-deploy | 0.981 |
| 78111f-eastlake-clinic-reply | 0.963 |
| 79115d-make-text-note | 1.187 |
| 7a1d9e-eastvale-board-pivot | 0.996 |
| HKUDS__nanobot-4129 | 0.995 |
| a2439e-marta-outbound-packet | 0.985 |
| apache__hugegraph-3037 | 0.894 |
| b6e11d-calculate-total-shipping-emissions | 0.948 |
| bb5136-ridership-publish-hold | 0.865 |
| e75ffc-patientbilling-cache-owner | 1.076 |
| fallow-rs__fallow-824 | 0.874 |
| harbor-framework__harbor-1764 | 1.089 |
| helidon-io__helidon-11979 | 0.905 |
| kubernetes-sigs__kueue-11619 | 1.371 |
| langchain4j__langchain4j-5315 | 1.014 |
| ueberdosis__tiptap-7896 | 0.899 |

**Gate.** Candidate solved 36, default 41 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.1509 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | default solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 0.962 | 0.1704 | 18 | 24 | 0.0547 | PASS |
| swe-rebench | 8 | 0.995 | 0.8828 | 18 | 17 | 0.8125 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median default, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |
|---|---|---|---|---|
| all | 1.010 | 1.010 | $0.1353 | $0.1232 |
| shellbench | 0.957 | 1.057 | $0.1703 | $0.1343 |
| swe-rebench | 1.095 | 0.944 | $0.1004 | $0.1075 |

## Candidate against codemode

**Primary.** R = 0.902 over 20 tasks (geomean of median candidate / median codemode cost), two-sided sign-flip p = 0.0639 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.517 |
| 39f287-briarlane-review-note | 0.887 |
| 3b2664-inbox-priya-sorting | 0.818 |
| 446234-fastship-department-charges | 0.956 |
| 507c59-storefront-plugin-deploy | 0.968 |
| 78111f-eastlake-clinic-reply | 0.809 |
| 79115d-make-text-note | 1.187 |
| 7a1d9e-eastvale-board-pivot | 0.782 |
| HKUDS__nanobot-4129 | 0.774 |
| a2439e-marta-outbound-packet | 0.932 |
| apache__hugegraph-3037 | 1.536 |
| b6e11d-calculate-total-shipping-emissions | 0.950 |
| bb5136-ridership-publish-hold | 1.167 |
| e75ffc-patientbilling-cache-owner | 0.942 |
| fallow-rs__fallow-824 | 0.774 |
| harbor-framework__harbor-1764 | 0.603 |
| helidon-io__helidon-11979 | 0.936 |
| kubernetes-sigs__kueue-11619 | 1.088 |
| langchain4j__langchain4j-5315 | 0.957 |
| ueberdosis__tiptap-7896 | 0.938 |

**Gate.** Candidate solved 36, codemode 39 over 60 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.3238 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | codemode solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 12 | 0.892 | 0.0713 | 18 | 24 | 0.0730 | PASS |
| swe-rebench | 8 | 0.919 | 0.4141 | 18 | 15 | 0.9375 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median codemode, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | codemode cost per solved |
|---|---|---|---|---|
| all | 1.317 | 1.053 | $0.1353 | $0.1425 |
| shellbench | 1.202 | 1.076 | $0.1703 | $0.1445 |
| swe-rebench | 1.512 | 1.019 | $0.1004 | $0.1394 |
