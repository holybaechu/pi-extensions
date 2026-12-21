# ab-fresh2-opus-5-5-issue-22

ab on claude-opus-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (32357b2f63f4)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 120 | 12,222 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 120 | 13,510 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 1.090 over 40 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.0063.

| task | ratio |
|---|---|
| finance-4014 | 2.303 |
| finance-4018 | 1.057 |
| finance-4034 | 1.136 |
| finance-4041 | 0.945 |
| finance-4048 | 1.012 |
| finance-4072 | 0.963 |
| finance-4073 | 1.072 |
| finance-4074 | 0.879 |
| finance-4078 | 1.033 |
| hr-5032 | 0.915 |
| hr-5048 | 1.036 |
| hr-5067 | 0.991 |
| hr-5085 | 0.934 |
| hr-5105 | 0.776 |
| hr-5122 | 0.927 |
| hr-5124 | 1.122 |
| hr-5127 | 1.004 |
| hr-5132 | 1.107 |
| marketing-1054 | 1.169 |
| marketing-1067 | 1.190 |
| marketing-1082 | 1.016 |
| marketing-1089 | 1.262 |
| marketing-1125 | 0.932 |
| marketing-1151 | 1.264 |
| marketing-1152 | 1.055 |
| marketing-1166 | 0.952 |
| marketing-1215 | 1.027 |
| operations-1204 | 0.993 |
| operations-1232 | 1.005 |
| operations-1277 | 0.970 |
| support-1413 | 1.019 |
| support-1432 | 1.236 |
| support-1448 | 2.350 |
| support-1450 | 1.007 |
| support-1503 | 1.068 |
| support-1511 | 1.400 |
| support-1515 | 1.073 |
| support-1543 | 1.061 |
| support-1545 | 1.458 |
| support-1557 | 1.046 |

**Gate.** Candidate solved 66, v1 64 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.8062 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 1.092 | 1.102 | $0.2436 | $0.2274 |

## Candidate against freehand

**Primary.** R = 0.811 over 40 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4014 | 1.671 |
| finance-4018 | 1.098 |
| finance-4034 | 0.764 |
| finance-4041 | 0.790 |
| finance-4048 | 0.864 |
| finance-4072 | 0.613 |
| finance-4073 | 0.777 |
| finance-4074 | 0.874 |
| finance-4078 | 0.674 |
| hr-5032 | 1.039 |
| hr-5048 | 0.480 |
| hr-5067 | 1.042 |
| hr-5085 | 0.900 |
| hr-5105 | 0.925 |
| hr-5122 | 0.530 |
| hr-5124 | 0.732 |
| hr-5127 | 0.821 |
| hr-5132 | 0.946 |
| marketing-1054 | 0.716 |
| marketing-1067 | 0.922 |
| marketing-1082 | 0.577 |
| marketing-1089 | 1.013 |
| marketing-1125 | 0.451 |
| marketing-1151 | 0.925 |
| marketing-1152 | 0.772 |
| marketing-1166 | 0.677 |
| marketing-1215 | 0.844 |
| operations-1204 | 0.860 |
| operations-1232 | 0.763 |
| operations-1277 | 0.629 |
| support-1413 | 0.737 |
| support-1432 | 0.920 |
| support-1448 | 1.418 |
| support-1450 | 0.729 |
| support-1503 | 0.852 |
| support-1511 | 0.728 |
| support-1515 | 0.914 |
| support-1543 | 0.866 |
| support-1545 | 1.081 |
| support-1557 | 0.595 |

**Gate.** Candidate solved 66, freehand 73 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.0946 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 0.835 | 0.987 | $0.2436 | $0.2584 |
