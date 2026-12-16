# ab-heldout-sonnet-5-5-guard-2

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; arms: baseline = pi:default, candidate = worktree (30ce99e7d532)

| arm | runs | median peak prompt | edits | undos | request errors | probe ok / missing / malformed |
|---|---|---|---|---|---|---|
| baseline | 69 | 18,232 | 0 | 0 | 0 | - |
| candidate | 70 | 16,210 | 0 | 0 | 0 | - |

**Primary.** R = 0.911 over 24 tasks (geomean of median candidate / median baseline cost), two-sided sign-flip p = 0.2558.

| task | ratio |
|---|---|
| 127933-radnor-portal-handoff | 0.634 |
| 39f287-briarlane-review-note | 0.901 |
| 446234-fastship-department-charges | 0.789 |
| 507c59-storefront-plugin-deploy | 1.031 |
| 78111f-eastlake-clinic-reply | 0.980 |
| 7a1d9e-eastvale-board-pivot | 1.046 |
| ArcadeData__arcadedb-4455 | 1.062 |
| Soju06__codex-lb-744 | 0.940 |
| b6e11d-calculate-total-shipping-emissions | 0.866 |
| e75ffc-patientbilling-cache-owner | 1.118 |
| finance-4035 | 1.095 |
| finance-4060 | 0.959 |
| floci-io__floci-1021 | 0.966 |
| kestra-io__kestra-16119 | 0.989 |
| microsoft__typescript-go-4194 | 1.415 |
| mui__base-ui-4903 | 0.193 |
| operations-1263 | 0.748 |
| operations-1398 | 1.127 |
| oxc-project__oxc-22623 | 1.011 |
| rest-sh__restish-337 | 0.896 |
| sales-503 | 1.367 |
| support-1423 | 0.788 |
| support-1481 | 1.067 |
| support-1580 | 0.968 |

**Gate.** Candidate solved 44, baseline 47 over 69 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.3318 that the candidate solves fewer: PASS.

**Excluded** (no final outcome):
- ArcadeData__arcadedb-4455 baseline rep 1: errored, Harbor exited 1 before a trial
- rest-sh__restish-337 candidate rep 1: errored, Harbor exited 1 before a trial
- rest-sh__restish-337 baseline rep 1: errored, Harbor exited 1 before a trial
- floci-io__floci-1021 baseline rep 1: errored, Harbor exited 1 before a trial
- floci-io__floci-1021 candidate rep 1: errored, Harbor exited 1 before a trial
