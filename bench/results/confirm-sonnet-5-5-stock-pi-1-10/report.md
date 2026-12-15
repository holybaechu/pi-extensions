# confirm-sonnet-5-5-stock-pi-1-10

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas plain; arms: default = pi:default, codemode = pi:codemode, candidate = 4a9342ef1abf56bc1621fb554db742b7c6868739 (4a9342ef1abf)

## Candidate against default

**Primary.** R = 0.928 over 28 tasks (geomean of median candidate / median default cost), two-sided sign-flip p = 0.0273.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.956 |
| 39f287-briarlane-review-note | 0.909 |
| 3b2664-inbox-priya-sorting | 1.029 |
| 446234-fastship-department-charges | 0.987 |
| 507c59-storefront-plugin-deploy | 1.013 |
| 78111f-eastlake-clinic-reply | 0.878 |
| 79115d-make-text-note | 1.047 |
| 7a1d9e-eastvale-board-pivot | 0.925 |
| HKUDS__nanobot-4129 | 1.218 |
| a2439e-marta-outbound-packet | 0.905 |
| apache__hugegraph-3037 | 0.782 |
| b6e11d-calculate-total-shipping-emissions | 1.164 |
| bb5136-ridership-publish-hold | 0.876 |
| e75ffc-patientbilling-cache-owner | 0.902 |
| fallow-rs__fallow-824 | 0.996 |
| finance-4066 | 1.309 |
| harbor-framework__harbor-1764 | 1.051 |
| helidon-io__helidon-11979 | 1.028 |
| hr-5058 | 0.902 |
| kubernetes-sigs__kueue-11619 | 0.837 |
| langchain4j__langchain4j-5315 | 0.916 |
| marketing-1135 | 0.914 |
| operations-1391 | 0.815 |
| sales-1116 | 0.748 |
| sales-4 | 0.723 |
| support-1410 | 0.655 |
| support-1574 | 0.676 |
| ueberdosis__tiptap-7896 | 1.185 |

**Gate.** Candidate solved 41, default 43 over 84 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.4119 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | default solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 0.823 | 0.0469 | 6 | 8 | 0.2500 | PASS |
| shellbench | 12 | 0.963 | 0.1514 | 21 | 17 | 0.9270 | PASS |
| swe-rebench | 8 | 0.991 | 0.8516 | 14 | 18 | 0.1094 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median default, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |
|---|---|---|---|---|
| all | 1.095 | 1.083 | $0.1450 | $0.1456 |
| automationbench | 1.036 | 1.015 | $0.1757 | $0.1622 |
| shellbench | 1.005 | 1.128 | $0.1477 | $0.1897 |
| swe-rebench | 1.316 | 1.087 | $0.1279 | $0.0964 |

## Candidate against codemode

**Primary.** R = 0.892 over 28 tasks (geomean of median candidate / median codemode cost), two-sided sign-flip p = 0.0029.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.681 |
| 39f287-briarlane-review-note | 0.890 |
| 3b2664-inbox-priya-sorting | 1.049 |
| 446234-fastship-department-charges | 0.942 |
| 507c59-storefront-plugin-deploy | 1.035 |
| 78111f-eastlake-clinic-reply | 0.867 |
| 79115d-make-text-note | 1.079 |
| 7a1d9e-eastvale-board-pivot | 0.880 |
| HKUDS__nanobot-4129 | 0.819 |
| a2439e-marta-outbound-packet | 0.932 |
| apache__hugegraph-3037 | 1.114 |
| b6e11d-calculate-total-shipping-emissions | 1.168 |
| bb5136-ridership-publish-hold | 0.830 |
| e75ffc-patientbilling-cache-owner | 0.925 |
| fallow-rs__fallow-824 | 0.642 |
| finance-4066 | 0.674 |
| harbor-framework__harbor-1764 | 0.966 |
| helidon-io__helidon-11979 | 1.041 |
| hr-5058 | 0.945 |
| kubernetes-sigs__kueue-11619 | 0.845 |
| langchain4j__langchain4j-5315 | 0.670 |
| marketing-1135 | 0.901 |
| operations-1391 | 0.825 |
| sales-1116 | 0.811 |
| sales-4 | 1.347 |
| support-1410 | 0.711 |
| support-1574 | 0.771 |
| ueberdosis__tiptap-7896 | 1.023 |

**Gate.** Candidate solved 41, codemode 43 over 84 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.4073 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | codemode solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 0.854 | 0.0859 | 6 | 6 | 1.0000 | PASS |
| shellbench | 12 | 0.931 | 0.1045 | 21 | 22 | 0.5000 | PASS |
| swe-rebench | 8 | 0.874 | 0.1172 | 14 | 15 | 0.5000 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median codemode, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | codemode cost per solved |
|---|---|---|---|---|
| all | 1.312 | 1.114 | $0.1450 | $0.1518 |
| automationbench | 1.184 | 1.004 | $0.1757 | $0.2090 |
| shellbench | 1.298 | 1.165 | $0.1477 | $0.1497 |
| swe-rebench | 1.479 | 1.157 | $0.1279 | $0.1318 |
