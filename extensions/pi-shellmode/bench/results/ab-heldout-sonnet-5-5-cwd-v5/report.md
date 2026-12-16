# ab-heldout-sonnet-5-5-cwd-v5

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: baseline = e4ad65d (e4ad65dba063), candidate = worktree (f7676ce7dc1e)

| arm | runs | median peak prompt | edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|
| baseline | 72 | 13,742 | 0 | 0 | 0 | - |
| candidate | 72 | 14,168 | 0 | 0 | 0 | - |

**Primary.** R = 0.967 over 24 tasks (geomean of median candidate / median baseline cost), two-sided sign-flip p = 0.8615.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.996 |
| 39f287-briarlane-review-note | 1.127 |
| 446234-fastship-department-charges | 0.860 |
| 507c59-storefront-plugin-deploy | 0.994 |
| 78111f-eastlake-clinic-reply | 0.953 |
| 7a1d9e-eastvale-board-pivot | 1.021 |
| ArcadeData__arcadedb-4455 | 1.023 |
| Soju06__codex-lb-744 | 0.984 |
| b6e11d-calculate-total-shipping-emissions | 1.017 |
| e75ffc-patientbilling-cache-owner | 1.069 |
| finance-4035 | 0.986 |
| finance-4060 | 1.009 |
| floci-io__floci-1021 | 0.987 |
| kestra-io__kestra-16119 | 1.103 |
| microsoft__typescript-go-4194 | 1.009 |
| mui__base-ui-4903 | 0.317 |
| operations-1263 | 1.016 |
| operations-1398 | 0.980 |
| oxc-project__oxc-22623 | 0.939 |
| rest-sh__restish-337 | 1.063 |
| sales-503 | 1.034 |
| support-1423 | 0.968 |
| support-1481 | 1.085 |
| support-1580 | 1.177 |

**Gate.** Candidate solved 54, baseline 50 over 72 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9270 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | baseline solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 1.030 | 0.2812 | 21 | 19 | 0.9375 | PASS |
| shellbench | 8 | 1.002 | 0.9375 | 15 | 13 | 0.9375 | PASS |
| swe-rebench | 8 | 0.877 | 0.7578 | 18 | 18 | 0.6875 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median baseline, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | baseline cost per solved |
|---|---|---|---|---|
| all | 0.981 | 0.983 | $0.1089 | $0.1157 |
| automationbench | 0.994 | 1.039 | $0.0589 | $0.0621 |
| shellbench | 0.998 | 1.004 | $0.1435 | $0.1617 |
| swe-rebench | 0.950 | 0.912 | $0.1384 | $0.1391 |
