# confirm-opus-5-5-stock-pi-1-10

ab on claude-opus-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas plain; arms: default = pi:default, codemode = pi:codemode, candidate = 4a9342ef1abf56bc1621fb554db742b7c6868739 (4a9342ef1abf)

## Candidate against default

**Primary.** R = 1.007 over 28 tasks (geomean of median candidate / median default cost), two-sided sign-flip p = 0.8497.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.932 |
| 39f287-briarlane-review-note | 1.084 |
| 3b2664-inbox-priya-sorting | 0.995 |
| 446234-fastship-department-charges | 1.069 |
| 507c59-storefront-plugin-deploy | 0.818 |
| 78111f-eastlake-clinic-reply | 1.046 |
| 79115d-make-text-note | 0.980 |
| 7a1d9e-eastvale-board-pivot | 0.955 |
| HKUDS__nanobot-4129 | 1.347 |
| a2439e-marta-outbound-packet | 1.043 |
| apache__hugegraph-3037 | 1.306 |
| b6e11d-calculate-total-shipping-emissions | 1.252 |
| bb5136-ridership-publish-hold | 1.113 |
| e75ffc-patientbilling-cache-owner | 0.848 |
| fallow-rs__fallow-824 | 1.241 |
| finance-4066 | 0.958 |
| harbor-framework__harbor-1764 | 1.040 |
| helidon-io__helidon-11979 | 1.064 |
| hr-5058 | 1.615 |
| kubernetes-sigs__kueue-11619 | 1.092 |
| langchain4j__langchain4j-5315 | 0.923 |
| marketing-1135 | 1.118 |
| operations-1391 | 0.748 |
| sales-1116 | 0.803 |
| sales-4 | 0.715 |
| support-1410 | 0.833 |
| support-1574 | 0.899 |
| ueberdosis__tiptap-7896 | 0.842 |

**Gate.** Candidate solved 55, default 59 over 84 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.2120 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | default solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 0.929 | 0.4531 | 10 | 10 | 0.6875 | PASS |
| shellbench | 12 | 1.005 | 0.8872 | 29 | 30 | 0.5000 | PASS |
| swe-rebench | 8 | 1.094 | 0.1562 | 16 | 19 | 0.1875 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median default, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |
|---|---|---|---|---|
| all | 1.210 | 1.182 | $0.4275 | $0.3814 |
| automationbench | 1.255 | 1.196 | $0.3509 | $0.3793 |
| shellbench | 1.091 | 1.171 | $0.3571 | $0.3397 |
| swe-rebench | 1.361 | 1.185 | $0.6029 | $0.4482 |

## Candidate against codemode

**Primary.** R = 1.007 over 28 tasks (geomean of median candidate / median codemode cost), two-sided sign-flip p = 0.8139.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.837 |
| 39f287-briarlane-review-note | 1.222 |
| 3b2664-inbox-priya-sorting | 0.994 |
| 446234-fastship-department-charges | 1.056 |
| 507c59-storefront-plugin-deploy | 0.913 |
| 78111f-eastlake-clinic-reply | 0.983 |
| 79115d-make-text-note | 0.886 |
| 7a1d9e-eastvale-board-pivot | 0.993 |
| HKUDS__nanobot-4129 | 1.035 |
| a2439e-marta-outbound-packet | 0.972 |
| apache__hugegraph-3037 | 1.376 |
| b6e11d-calculate-total-shipping-emissions | 1.332 |
| bb5136-ridership-publish-hold | 1.207 |
| e75ffc-patientbilling-cache-owner | 1.040 |
| fallow-rs__fallow-824 | 1.212 |
| finance-4066 | 1.045 |
| harbor-framework__harbor-1764 | 0.931 |
| helidon-io__helidon-11979 | 1.068 |
| hr-5058 | 1.181 |
| kubernetes-sigs__kueue-11619 | 1.087 |
| langchain4j__langchain4j-5315 | 0.885 |
| marketing-1135 | 1.000 |
| operations-1391 | 0.738 |
| sales-1116 | 0.834 |
| sales-4 | 0.953 |
| support-1410 | 0.837 |
| support-1574 | 0.998 |
| ueberdosis__tiptap-7896 | 0.879 |

**Gate.** Candidate solved 55, codemode 59 over 84 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.2272 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | codemode solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 0.939 | 0.2344 | 10 | 9 | 0.8750 | PASS |
| shellbench | 12 | 1.027 | 0.5186 | 29 | 30 | 0.5000 | PASS |
| swe-rebench | 8 | 1.048 | 0.4609 | 16 | 20 | 0.1094 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median codemode, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | codemode cost per solved |
|---|---|---|---|---|
| all | 1.248 | 1.348 | $0.4275 | $0.3765 |
| automationbench | 1.229 | 1.230 | $0.3509 | $0.4169 |
| shellbench | 1.226 | 1.452 | $0.3571 | $0.3304 |
| swe-rebench | 1.303 | 1.322 | $0.6029 | $0.4276 |
