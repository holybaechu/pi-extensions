# ab-fresh2-sonnet-5-5-issue-22

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (32357b2f63f4)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 120 | 10,494 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 120 | 10,200 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 1.002 over 40 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.8780.

| task | ratio |
|---|---|
| finance-4014 | 1.015 |
| finance-4018 | 1.074 |
| finance-4034 | 1.032 |
| finance-4041 | 1.016 |
| finance-4048 | 0.903 |
| finance-4072 | 0.904 |
| finance-4073 | 1.142 |
| finance-4074 | 0.998 |
| finance-4078 | 1.027 |
| hr-5032 | 1.182 |
| hr-5048 | 1.094 |
| hr-5067 | 1.084 |
| hr-5085 | 1.006 |
| hr-5105 | 0.849 |
| hr-5122 | 0.988 |
| hr-5124 | 0.988 |
| hr-5127 | 0.972 |
| hr-5132 | 0.961 |
| marketing-1054 | 1.026 |
| marketing-1067 | 0.945 |
| marketing-1082 | 0.860 |
| marketing-1089 | 0.971 |
| marketing-1125 | 1.022 |
| marketing-1151 | 1.134 |
| marketing-1152 | 0.995 |
| marketing-1166 | 1.008 |
| marketing-1215 | 0.958 |
| operations-1204 | 0.974 |
| operations-1232 | 1.093 |
| operations-1277 | 0.996 |
| support-1413 | 1.023 |
| support-1432 | 0.993 |
| support-1448 | 1.018 |
| support-1450 | 1.005 |
| support-1503 | 1.032 |
| support-1511 | 0.966 |
| support-1515 | 0.957 |
| support-1543 | 0.977 |
| support-1545 | 0.990 |
| support-1557 | 0.977 |

**Gate.** Candidate solved 44, v1 46 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.3633 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 1.004 | 0.991 | $0.1184 | $0.1124 |

## Candidate against freehand

**Primary.** R = 0.759 over 40 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4014 | 0.709 |
| finance-4018 | 1.080 |
| finance-4034 | 0.737 |
| finance-4041 | 0.744 |
| finance-4048 | 0.765 |
| finance-4072 | 0.629 |
| finance-4073 | 0.896 |
| finance-4074 | 0.776 |
| finance-4078 | 0.692 |
| hr-5032 | 1.086 |
| hr-5048 | 0.879 |
| hr-5067 | 0.462 |
| hr-5085 | 0.528 |
| hr-5105 | 0.593 |
| hr-5122 | 0.690 |
| hr-5124 | 0.916 |
| hr-5127 | 1.010 |
| hr-5132 | 0.734 |
| marketing-1054 | 0.637 |
| marketing-1067 | 0.971 |
| marketing-1082 | 0.579 |
| marketing-1089 | 0.694 |
| marketing-1125 | 1.059 |
| marketing-1151 | 0.849 |
| marketing-1152 | 0.742 |
| marketing-1166 | 0.735 |
| marketing-1215 | 0.760 |
| operations-1204 | 0.669 |
| operations-1232 | 0.887 |
| operations-1277 | 0.908 |
| support-1413 | 0.722 |
| support-1432 | 0.737 |
| support-1448 | 0.620 |
| support-1450 | 0.682 |
| support-1503 | 0.808 |
| support-1511 | 0.769 |
| support-1515 | 0.678 |
| support-1543 | 0.981 |
| support-1545 | 0.754 |
| support-1557 | 0.725 |

**Gate.** Candidate solved 44, freehand 39 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9283 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 0.888 | 0.781 | $0.1184 | $0.1741 |
