# ab-heldout-sonnet-5-5-cwd

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: baseline = e4ad65d (e4ad65dba063), candidate = worktree (aee23caeadd3)

| arm | runs | median peak prompt | edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|
| baseline | 72 | 14,186 | 0 | 0 | 0 | - |
| candidate | 72 | 13,927 | 0 | 0 | 0 | - |

**Primary.** R = 1.001 over 24 tasks (geomean of median candidate / median baseline cost), two-sided sign-flip p = 0.9946.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 1.082 |
| 39f287-briarlane-review-note | 0.888 |
| 446234-fastship-department-charges | 1.126 |
| 507c59-storefront-plugin-deploy | 1.080 |
| 78111f-eastlake-clinic-reply | 1.036 |
| 7a1d9e-eastvale-board-pivot | 1.077 |
| ArcadeData__arcadedb-4455 | 0.936 |
| Soju06__codex-lb-744 | 1.024 |
| b6e11d-calculate-total-shipping-emissions | 0.977 |
| e75ffc-patientbilling-cache-owner | 0.886 |
| finance-4035 | 0.996 |
| finance-4060 | 1.022 |
| floci-io__floci-1021 | 1.045 |
| kestra-io__kestra-16119 | 1.029 |
| microsoft__typescript-go-4194 | 0.466 |
| mui__base-ui-4903 | 1.228 |
| operations-1263 | 1.031 |
| operations-1398 | 1.107 |
| oxc-project__oxc-22623 | 0.992 |
| rest-sh__restish-337 | 1.122 |
| sales-503 | 1.082 |
| support-1423 | 1.047 |
| support-1481 | 1.024 |
| support-1580 | 1.020 |

**Gate.** Candidate solved 59, baseline 50 over 72 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9904 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | baseline solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| automationbench | 8 | 1.041 | 0.0156 | 21 | 20 | 0.8750 | PASS |
| shellbench | 8 | 1.015 | 0.6484 | 18 | 16 | 0.8906 | PASS |
| swe-rebench | 8 | 0.949 | 0.8984 | 20 | 14 | 0.9893 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median baseline, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | baseline cost per solved |
|---|---|---|---|---|
| all | 0.987 | 1.005 | $0.1046 | $0.1250 |
| automationbench | 0.997 | 1.019 | $0.0593 | $0.0597 |
| shellbench | 0.986 | 1.028 | $0.1226 | $0.1331 |
| swe-rebench | 0.977 | 0.967 | $0.1359 | $0.2089 |
