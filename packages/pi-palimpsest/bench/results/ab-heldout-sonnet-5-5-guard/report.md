# ab-heldout-sonnet-5-5-guard

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; arms: baseline = pi:default, candidate = worktree (f4b8a46fddd6)

| arm | runs | median peak prompt | edits | undos | request errors | probe ok / missing / malformed |
|---|---|---|---|---|---|---|
| baseline | 72 | 18,046 | 0 | 0 | 0 | - |
| candidate | 72 | 15,475 | 0 | 0 | 0 | - |

**Primary.** R = 0.852 over 24 tasks (geomean of median candidate / median baseline cost), two-sided sign-flip p = 0.0009.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.503 |
| 39f287-briarlane-review-note | 0.816 |
| 446234-fastship-department-charges | 0.795 |
| 507c59-storefront-plugin-deploy | 0.982 |
| 78111f-eastlake-clinic-reply | 0.865 |
| 7a1d9e-eastvale-board-pivot | 0.823 |
| ArcadeData__arcadedb-4455 | 1.019 |
| Soju06__codex-lb-744 | 0.895 |
| b6e11d-calculate-total-shipping-emissions | 0.970 |
| e75ffc-patientbilling-cache-owner | 0.637 |
| finance-4035 | 0.685 |
| finance-4060 | 0.885 |
| floci-io__floci-1021 | 0.931 |
| kestra-io__kestra-16119 | 1.038 |
| microsoft__typescript-go-4194 | 0.418 |
| mui__base-ui-4903 | 0.901 |
| operations-1263 | 0.900 |
| operations-1398 | 1.055 |
| oxc-project__oxc-22623 | 1.053 |
| rest-sh__restish-337 | 0.869 |
| sales-503 | 0.694 |
| support-1423 | 1.148 |
| support-1481 | 1.025 |
| support-1580 | 1.064 |

**Gate.** Candidate solved 41, baseline 52 over 72 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.0173 that the candidate solves fewer: FAIL.
