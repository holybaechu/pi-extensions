# confirm-opus-5-5-stock-pi

ab on claude-opus-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas plain; arms: default = pi:default, codemode = pi:codemode, candidate = 991f1b073f2f05356d92ccec8da36432c9253a2a (991f1b073f2f)

## Candidate against default

**Primary.** R = 0.957 over 28 tasks (geomean of median candidate / median default cost), two-sided sign-flip p = 0.1481.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.149 |
| 39f287-briarlane-review-note | 0.825 |
| 3b2664-inbox-priya-sorting | 1.094 |
| 446234-fastship-department-charges | 0.997 |
| 507c59-storefront-plugin-deploy | 1.017 |
| 78111f-eastlake-clinic-reply | 1.000 |
| 79115d-make-text-note | 1.020 |
| 7a1d9e-eastvale-board-pivot | 1.005 |
| HKUDS__nanobot-4129 | 0.782 |
| a2439e-marta-outbound-packet | 1.027 |
| apache__hugegraph-3037 | 0.883 |
| b6e11d-calculate-total-shipping-emissions | 1.235 |
| bb5136-ridership-publish-hold | 0.899 |
| e75ffc-patientbilling-cache-owner | 1.035 |
| fallow-rs__fallow-824 | 1.218 |
| finance-4066 | 0.848 |
| harbor-framework__harbor-1764 | 0.886 |
| helidon-io__helidon-11979 | 1.189 |
| hr-5058 | 0.838 |
| kubernetes-sigs__kueue-11619 | 1.124 |
| langchain4j__langchain4j-5315 | 0.884 |
| marketing-1135 | 1.030 |
| operations-1391 | 0.769 |
| sales-1116 | 0.740 |
| sales-4 | 0.759 |
| support-1410 | 0.803 |
| support-1574 | 0.878 |
| ueberdosis__tiptap-7896 | 1.182 |

**Gate.** Candidate solved 52, default 55 over 84 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.3036 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | default solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 0.829 | 0.0156 | 6 | 10 | 0.0625 | PASS |
| shellbench | 12 | 1.020 | 0.5234 | 28 | 28 | 0.6367 | PASS |
| swe-rebench | 8 | 1.005 | 0.9766 | 18 | 17 | 0.8750 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median default, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |
|---|---|---|---|---|
| all | 1.129 | 1.144 | $0.4185 | $0.4144 |
| automationbench | 1.008 | 1.130 | $0.5819 | $0.4344 |
| shellbench | 1.174 | 1.233 | $0.3540 | $0.3472 |
| swe-rebench | 1.191 | 1.037 | $0.4644 | $0.5135 |

## Candidate against codemode

**Primary.** R = 0.947 over 28 tasks (geomean of median candidate / median codemode cost), two-sided sign-flip p = 0.1459.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.045 |
| 39f287-briarlane-review-note | 0.898 |
| 3b2664-inbox-priya-sorting | 0.922 |
| 446234-fastship-department-charges | 1.113 |
| 507c59-storefront-plugin-deploy | 1.117 |
| 78111f-eastlake-clinic-reply | 1.051 |
| 79115d-make-text-note | 0.967 |
| 7a1d9e-eastvale-board-pivot | 0.843 |
| HKUDS__nanobot-4129 | 0.535 |
| a2439e-marta-outbound-packet | 0.928 |
| apache__hugegraph-3037 | 1.034 |
| b6e11d-calculate-total-shipping-emissions | 1.134 |
| bb5136-ridership-publish-hold | 1.067 |
| e75ffc-patientbilling-cache-owner | 1.250 |
| fallow-rs__fallow-824 | 1.108 |
| finance-4066 | 0.775 |
| harbor-framework__harbor-1764 | 0.970 |
| helidon-io__helidon-11979 | 1.008 |
| hr-5058 | 0.836 |
| kubernetes-sigs__kueue-11619 | 1.410 |
| langchain4j__langchain4j-5315 | 0.964 |
| marketing-1135 | 0.827 |
| operations-1391 | 0.809 |
| sales-1116 | 0.753 |
| sales-4 | 0.773 |
| support-1410 | 0.773 |
| support-1574 | 0.906 |
| ueberdosis__tiptap-7896 | 1.154 |

**Gate.** Candidate solved 52, codemode 52 over 84 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.5927 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | codemode solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 0.805 | 0.0078 | 6 | 11 | 0.0312 | FAIL |
| shellbench | 12 | 1.022 | 0.5259 | 28 | 22 | 0.9961 | PASS |
| swe-rebench | 8 | 0.992 | 0.9375 | 18 | 19 | 0.5000 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median codemode, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | codemode cost per solved |
|---|---|---|---|---|
| all | 1.197 | 1.267 | $0.4185 | $0.4371 |
| automationbench | 1.073 | 1.065 | $0.5819 | $0.3933 |
| shellbench | 1.234 | 1.473 | $0.3540 | $0.4400 |
| swe-rebench | 1.275 | 1.202 | $0.4644 | $0.4590 |
