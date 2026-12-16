# ab-heldout-sonnet-5-5-cwd-rule

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: baseline = e4ad65d (e4ad65dba063), candidate = worktree (2547f9c277f3)

| arm | runs | median peak prompt | edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|
| baseline | 24 | 14,422 | 0 | 0 | 0 | - |
| candidate | 24 | 14,096 | 0 | 0 | 0 | - |

**Primary.** R = 0.996 over 24 tasks (geomean of median candidate / median baseline cost), two-sided sign-flip p = 0.9013.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.787 |
| 39f287-briarlane-review-note | 1.270 |
| 446234-fastship-department-charges | 0.834 |
| 507c59-storefront-plugin-deploy | 0.991 |
| 78111f-eastlake-clinic-reply | 0.933 |
| 7a1d9e-eastvale-board-pivot | 0.675 |
| ArcadeData__arcadedb-4455 | 0.990 |
| Soju06__codex-lb-744 | 1.041 |
| b6e11d-calculate-total-shipping-emissions | 0.907 |
| e75ffc-patientbilling-cache-owner | 1.038 |
| finance-4035 | 0.998 |
| finance-4060 | 1.199 |
| floci-io__floci-1021 | 1.022 |
| kestra-io__kestra-16119 | 1.011 |
| microsoft__typescript-go-4194 | 1.487 |
| mui__base-ui-4903 | 0.873 |
| operations-1263 | 0.996 |
| operations-1398 | 0.911 |
| oxc-project__oxc-22623 | 1.028 |
| rest-sh__restish-337 | 1.169 |
| sales-503 | 1.057 |
| support-1423 | 0.940 |
| support-1481 | 0.830 |
| support-1580 | 1.231 |

**Gate.** Candidate solved 19, baseline 21 over 24 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.3438 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | baseline solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 1.012 | 0.8438 | 6 | 8 | 0.2500 | PASS |
| shellbench | 8 | 0.915 | 0.2109 | 7 | 7 | 0.7500 | PASS |
| swe-rebench | 8 | 1.066 | 0.2656 | 6 | 6 | 0.7500 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median baseline, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | baseline cost per solved |
|---|---|---|---|---|
| all | 0.890 | 1.046 | $0.1013 | $0.0950 |
| automationbench | 0.976 | 0.984 | $0.0665 | $0.0491 |
| shellbench | 0.971 | 1.026 | $0.1007 | $0.1116 |
| swe-rebench | 0.744 | 1.134 | $0.1368 | $0.1368 |
