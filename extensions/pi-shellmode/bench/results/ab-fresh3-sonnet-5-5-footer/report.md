# ab-fresh3-sonnet-5-5-footer

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (4b7ab0f5861e)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 120 | 10,208 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 120 | 10,691 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 1.015 over 40 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.2445.

| task | ratio |
|---|---|
| finance-4010 | 1.017 |
| finance-4013 | 1.022 |
| finance-4023 | 1.047 |
| finance-4053 | 0.981 |
| finance-4054 | 0.994 |
| finance-4056 | 1.120 |
| finance-4057 | 1.021 |
| finance-4070 | 1.022 |
| finance-4096 | 0.990 |
| finance-4097 | 0.958 |
| hr-5039 | 0.890 |
| hr-5070 | 0.999 |
| hr-5074 | 1.036 |
| hr-5079 | 1.066 |
| hr-5096 | 1.381 |
| hr-5099 | 0.962 |
| hr-5104 | 1.127 |
| hr-5110 | 0.988 |
| hr-5116 | 0.898 |
| hr-5130 | 0.936 |
| marketing-1003 | 1.034 |
| marketing-1006 | 0.911 |
| marketing-1041 | 1.023 |
| marketing-1063 | 1.037 |
| marketing-1090 | 1.055 |
| marketing-1099 | 0.896 |
| marketing-1194 | 1.019 |
| marketing-1196 | 1.056 |
| marketing-1202 | 1.013 |
| marketing-1609 | 1.132 |
| support-1414 | 1.030 |
| support-1458 | 0.965 |
| support-1489 | 0.935 |
| support-1495 | 1.035 |
| support-1509 | 1.047 |
| support-1527 | 0.993 |
| support-1529 | 0.898 |
| support-1571 | 1.063 |
| support-1579 | 1.064 |
| support-1587 | 1.075 |

**Gate.** Candidate solved 51, v1 49 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9375 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 1.006 | 0.990 | $0.1040 | $0.1059 |

## Candidate against freehand

**Primary.** R = 0.712 over 40 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4010 | 0.685 |
| finance-4013 | 0.794 |
| finance-4023 | 0.711 |
| finance-4053 | 0.654 |
| finance-4054 | 0.634 |
| finance-4056 | 0.795 |
| finance-4057 | 0.864 |
| finance-4070 | 0.686 |
| finance-4096 | 0.671 |
| finance-4097 | 0.544 |
| hr-5039 | 0.588 |
| hr-5070 | 0.610 |
| hr-5074 | 0.780 |
| hr-5079 | 0.658 |
| hr-5096 | 0.695 |
| hr-5099 | 0.555 |
| hr-5104 | 1.018 |
| hr-5110 | 0.624 |
| hr-5116 | 0.564 |
| hr-5130 | 0.763 |
| marketing-1003 | 0.847 |
| marketing-1006 | 0.824 |
| marketing-1041 | 0.975 |
| marketing-1063 | 0.612 |
| marketing-1090 | 0.739 |
| marketing-1099 | 0.773 |
| marketing-1194 | 0.628 |
| marketing-1196 | 0.509 |
| marketing-1202 | 0.801 |
| marketing-1609 | 1.034 |
| support-1414 | 0.689 |
| support-1458 | 0.837 |
| support-1489 | 0.621 |
| support-1495 | 0.889 |
| support-1509 | 0.641 |
| support-1527 | 0.624 |
| support-1529 | 0.746 |
| support-1571 | 0.655 |
| support-1579 | 0.788 |
| support-1587 | 0.740 |

**Gate.** Candidate solved 51, freehand 50 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.7461 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 0.811 | 0.742 | $0.1040 | $0.1465 |
