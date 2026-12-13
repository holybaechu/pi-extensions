# confirm-sonnet-5-5-stock-pi

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas plain; arms: default = pi:default, codemode = pi:codemode, candidate = 991f1b073f2f05356d92ccec8da36432c9253a2a (991f1b073f2f)

## Candidate against default

**Primary.** R = 0.970 over 28 tasks (geomean of median candidate / median default cost), two-sided sign-flip p = 0.5137.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.194 |
| 39f287-briarlane-review-note | 1.197 |
| 3b2664-inbox-priya-sorting | 0.881 |
| 446234-fastship-department-charges | 1.001 |
| 507c59-storefront-plugin-deploy | 0.801 |
| 78111f-eastlake-clinic-reply | 0.959 |
| 79115d-make-text-note | 1.213 |
| 7a1d9e-eastvale-board-pivot | 0.792 |
| HKUDS__nanobot-4129 | 1.055 |
| a2439e-marta-outbound-packet | 1.007 |
| apache__hugegraph-3037 | 1.175 |
| b6e11d-calculate-total-shipping-emissions | 1.109 |
| bb5136-ridership-publish-hold | 0.951 |
| e75ffc-patientbilling-cache-owner | 1.078 |
| fallow-rs__fallow-824 | 0.868 |
| finance-4066 | 0.699 |
| harbor-framework__harbor-1764 | 0.924 |
| helidon-io__helidon-11979 | 1.372 |
| hr-5058 | 0.862 |
| kubernetes-sigs__kueue-11619 | 1.010 |
| langchain4j__langchain4j-5315 | 1.495 |
| marketing-1135 | 0.778 |
| operations-1391 | 0.966 |
| sales-1116 | 0.640 |
| sales-4 | 1.766 |
| support-1410 | 0.606 |
| support-1574 | 0.740 |
| ueberdosis__tiptap-7896 | 0.834 |

**Gate.** Candidate solved 43, default 41 over 84 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.7880 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | default solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 0.832 | 0.1719 | 4 | 6 | 0.2500 | PASS |
| shellbench | 12 | 1.005 | 0.8970 | 20 | 19 | 0.7734 | PASS |
| swe-rebench | 8 | 1.070 | 0.3984 | 19 | 16 | 0.9688 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median default, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |
|---|---|---|---|---|
| all | 0.940 | 1.020 | $0.1427 | $0.1520 |
| automationbench | 0.950 | 0.867 | $0.2573 | $0.2088 |
| shellbench | 1.030 | 1.122 | $0.1589 | $0.1670 |
| swe-rebench | 0.812 | 1.039 | $0.1016 | $0.1129 |

## Candidate against codemode

**Primary.** R = 0.948 over 28 tasks (geomean of median candidate / median codemode cost), two-sided sign-flip p = 0.2848.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.737 |
| 39f287-briarlane-review-note | 0.987 |
| 3b2664-inbox-priya-sorting | 0.972 |
| 446234-fastship-department-charges | 0.937 |
| 507c59-storefront-plugin-deploy | 1.063 |
| 78111f-eastlake-clinic-reply | 1.038 |
| 79115d-make-text-note | 1.224 |
| 7a1d9e-eastvale-board-pivot | 0.730 |
| HKUDS__nanobot-4129 | 0.712 |
| a2439e-marta-outbound-packet | 0.942 |
| apache__hugegraph-3037 | 0.809 |
| b6e11d-calculate-total-shipping-emissions | 1.082 |
| bb5136-ridership-publish-hold | 0.846 |
| e75ffc-patientbilling-cache-owner | 1.210 |
| fallow-rs__fallow-824 | 0.997 |
| finance-4066 | 0.595 |
| harbor-framework__harbor-1764 | 0.766 |
| helidon-io__helidon-11979 | 1.125 |
| hr-5058 | 0.905 |
| kubernetes-sigs__kueue-11619 | 0.936 |
| langchain4j__langchain4j-5315 | 1.851 |
| marketing-1135 | 0.703 |
| operations-1391 | 0.913 |
| sales-1116 | 0.713 |
| sales-4 | 1.249 |
| support-1410 | 0.733 |
| support-1574 | 0.740 |
| ueberdosis__tiptap-7896 | 0.964 |

**Gate.** Candidate solved 43, codemode 41 over 84 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.8062 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | codemode solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 0.800 | 0.0391 | 4 | 6 | 0.2500 | PASS |
| shellbench | 12 | 1.040 | 0.5732 | 20 | 18 | 0.9375 | PASS |
| swe-rebench | 8 | 0.976 | 0.8672 | 19 | 17 | 0.8906 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median codemode, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | codemode cost per solved |
|---|---|---|---|---|
| all | 1.027 | 1.106 | $0.1427 | $0.1615 |
| automationbench | 0.860 | 0.935 | $0.2573 | $0.2164 |
| shellbench | 1.064 | 1.202 | $0.1589 | $0.1736 |
| swe-rebench | 1.163 | 1.154 | $0.1016 | $0.1293 |
