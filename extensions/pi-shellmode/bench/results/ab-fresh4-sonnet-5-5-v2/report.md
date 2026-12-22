# ab-fresh4-sonnet-5-5-v2

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (beac8b9ee4d4)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 200 | 9,600 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 200 | 8,678 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 0.932 over 40 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.0008.

| task | ratio |
|---|---|
| finance-4002 | 1.130 |
| finance-4006 | 0.872 |
| finance-4008 | 1.063 |
| finance-4009 | 1.008 |
| finance-4011 | 0.812 |
| finance-4038 | 0.886 |
| finance-4055 | 0.929 |
| finance-4075 | 0.968 |
| finance-4083 | 1.096 |
| finance-4085 | 1.623 |
| hr-5021 | 0.904 |
| hr-5042 | 0.997 |
| hr-5057 | 0.739 |
| hr-5083 | 0.819 |
| hr-5101 | 1.108 |
| hr-5108 | 0.843 |
| hr-5109 | 0.963 |
| hr-5125 | 1.027 |
| hr-5129 | 0.926 |
| hr-5135 | 0.836 |
| marketing-1024 | 0.916 |
| marketing-1030 | 0.870 |
| marketing-1040 | 0.899 |
| marketing-1055 | 0.943 |
| marketing-1080 | 0.892 |
| marketing-1087 | 0.959 |
| marketing-1128 | 0.831 |
| marketing-1138 | 0.917 |
| marketing-1190 | 0.881 |
| marketing-1204 | 0.896 |
| support-1404 | 0.827 |
| support-1409 | 1.035 |
| support-1419 | 0.947 |
| support-1468 | 0.932 |
| support-1514 | 0.899 |
| support-1518 | 0.900 |
| support-1530 | 0.880 |
| support-1549 | 0.870 |
| support-1594 | 0.920 |
| support-1597 | 0.855 |

**Gate.** Candidate solved 96, v1 92 over 200 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.8463 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 1.027 | 1.010 | $0.0821 | $0.0926 |

## Candidate against freehand

**Primary.** R = 0.670 over 40 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4002 | 0.737 |
| finance-4006 | 0.637 |
| finance-4008 | 0.645 |
| finance-4009 | 0.728 |
| finance-4011 | 0.589 |
| finance-4038 | 0.566 |
| finance-4055 | 0.616 |
| finance-4075 | 0.638 |
| finance-4083 | 0.919 |
| finance-4085 | 0.710 |
| hr-5021 | 0.395 |
| hr-5042 | 0.462 |
| hr-5057 | 0.468 |
| hr-5083 | 0.718 |
| hr-5101 | 0.700 |
| hr-5108 | 0.724 |
| hr-5109 | 0.756 |
| hr-5125 | 0.815 |
| hr-5129 | 0.694 |
| hr-5135 | 0.846 |
| marketing-1024 | 0.863 |
| marketing-1030 | 0.690 |
| marketing-1040 | 0.561 |
| marketing-1055 | 0.666 |
| marketing-1080 | 0.738 |
| marketing-1087 | 0.683 |
| marketing-1128 | 0.644 |
| marketing-1138 | 0.662 |
| marketing-1190 | 0.658 |
| marketing-1204 | 0.712 |
| support-1404 | 0.638 |
| support-1409 | 0.668 |
| support-1419 | 0.653 |
| support-1468 | 0.825 |
| support-1514 | 0.685 |
| support-1518 | 0.627 |
| support-1530 | 0.701 |
| support-1549 | 0.735 |
| support-1594 | 0.728 |
| support-1597 | 0.648 |

**Gate.** Candidate solved 96, freehand 92 over 200 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.8042 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 0.820 | 0.778 | $0.0821 | $0.1267 |
