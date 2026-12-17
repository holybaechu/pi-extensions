# ab-heldout-sonnet-5-5-modes

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; arms: codemode = pi:codemode, default = pi:default, candidate = worktree (1eb58760add2)

| arm | runs | median peak prompt | edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|
| codemode | 48 | 16,958 | 0 | 0 | 0 | - |
| default | 48 | 15,665 | 0 | 0 | 0 | - |
| candidate | 48 | 16,045 | 0 | 0 | 0 | - |

## Candidate against codemode

**Primary.** R = 0.980 over 16 tasks (geomean of median candidate / median codemode cost), two-sided sign-flip p = 0.8665 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.577 |
| 39f287-briarlane-review-note | 0.934 |
| 446234-fastship-department-charges | 0.972 |
| 507c59-storefront-plugin-deploy | 0.951 |
| 78111f-eastlake-clinic-reply | 0.874 |
| 7a1d9e-eastvale-board-pivot | 0.945 |
| ArcadeData__arcadedb-4455 | 0.954 |
| Soju06__codex-lb-744 | 1.212 |
| b6e11d-calculate-total-shipping-emissions | 0.968 |
| e75ffc-patientbilling-cache-owner | 0.934 |
| floci-io__floci-1021 | 0.952 |
| kestra-io__kestra-16119 | 0.886 |
| microsoft__typescript-go-4194 | 0.803 |
| mui__base-ui-4903 | 3.070 |
| oxc-project__oxc-22623 | 0.830 |
| rest-sh__restish-337 | 0.980 |

**Gate.** Candidate solved 35, codemode 29 over 48 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9807 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | codemode solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 8 | 0.884 | 0.0078 | 16 | 14 | 0.8906 | PASS |
| swe-rebench | 8 | 1.087 | 0.8828 | 19 | 15 | 0.9844 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median codemode, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | codemode cost per solved |
|---|---|---|---|---|
| all | 1.156 | 1.078 | $0.1389 | $0.1699 |
| shellbench | 0.895 | 1.032 | $0.1318 | $0.1681 |
| swe-rebench | 1.494 | 1.127 | $0.1449 | $0.1715 |

## Candidate against default

**Primary.** R = 1.023 over 16 tasks (geomean of median candidate / median default cost), two-sided sign-flip p = 0.8406 (exact).

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.904 |
| 39f287-briarlane-review-note | 1.114 |
| 446234-fastship-department-charges | 0.872 |
| 507c59-storefront-plugin-deploy | 0.957 |
| 78111f-eastlake-clinic-reply | 0.929 |
| 7a1d9e-eastvale-board-pivot | 0.766 |
| ArcadeData__arcadedb-4455 | 1.063 |
| Soju06__codex-lb-744 | 1.062 |
| b6e11d-calculate-total-shipping-emissions | 0.987 |
| e75ffc-patientbilling-cache-owner | 1.004 |
| floci-io__floci-1021 | 0.985 |
| kestra-io__kestra-16119 | 0.973 |
| microsoft__typescript-go-4194 | 0.441 |
| mui__base-ui-4903 | 3.989 |
| oxc-project__oxc-22623 | 1.140 |
| rest-sh__restish-337 | 1.121 |

**Gate.** Candidate solved 35, default 34 over 48 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.7256 that the candidate solves fewer: PASS.

**By source.** The same rule over each source's tasks alone.

| source | tasks | R | p | candidate solved | default solved | gate p | gate |
|---|---|---|---|---|---|---|---|
| shellbench | 8 | 0.937 | 0.1250 | 16 | 18 | 0.3125 | PASS |
| swe-rebench | 8 | 1.118 | 0.5312 | 19 | 16 | 0.9375 | PASS |

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median default, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |
|---|---|---|---|---|
| all | 1.222 | 1.097 | $0.1389 | $0.1337 |
| shellbench | 0.961 | 1.063 | $0.1318 | $0.1205 |
| swe-rebench | 1.554 | 1.131 | $0.1449 | $0.1485 |
