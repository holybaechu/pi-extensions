# ab-fresh4-opus-5-5-v2

ab on claude-opus-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (beac8b9ee4d4)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 199 | 12,932 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 198 | 11,478 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 0.949 over 40 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.0199.

| task | ratio |
|---|---|
| finance-4002 | 0.865 |
| finance-4006 | 0.877 |
| finance-4008 | 0.943 |
| finance-4009 | 0.805 |
| finance-4011 | 0.904 |
| finance-4038 | 0.986 |
| finance-4055 | 1.052 |
| finance-4075 | 0.821 |
| finance-4083 | 0.804 |
| finance-4085 | 0.896 |
| hr-5021 | 0.757 |
| hr-5042 | 1.191 |
| hr-5057 | 1.056 |
| hr-5083 | 0.879 |
| hr-5101 | 0.917 |
| hr-5108 | 1.240 |
| hr-5109 | 0.983 |
| hr-5125 | 0.634 |
| hr-5129 | 1.127 |
| hr-5135 | 0.937 |
| marketing-1024 | 0.926 |
| marketing-1030 | 0.908 |
| marketing-1040 | 0.899 |
| marketing-1055 | 1.055 |
| marketing-1080 | 1.091 |
| marketing-1087 | 1.025 |
| marketing-1128 | 0.888 |
| marketing-1138 | 1.217 |
| marketing-1190 | 0.799 |
| marketing-1204 | 0.874 |
| support-1404 | 1.150 |
| support-1409 | 1.180 |
| support-1419 | 0.995 |
| support-1468 | 0.889 |
| support-1514 | 0.969 |
| support-1518 | 1.000 |
| support-1530 | 0.867 |
| support-1549 | 0.941 |
| support-1594 | 1.027 |
| support-1597 | 0.922 |

**Gate.** Candidate solved 108, v1 112 over 198 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.2706 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 0.990 | 1.026 | $0.2222 | $0.2244 |

## Candidate against freehand

**Primary.** R = 0.723 over 40 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4002 | 0.575 |
| finance-4006 | 0.583 |
| finance-4008 | 0.640 |
| finance-4009 | 0.647 |
| finance-4011 | 0.549 |
| finance-4038 | 0.717 |
| finance-4055 | 0.821 |
| finance-4075 | 0.715 |
| finance-4083 | 0.863 |
| finance-4085 | 0.633 |
| hr-5021 | 0.774 |
| hr-5042 | 0.946 |
| hr-5057 | 0.943 |
| hr-5083 | 0.674 |
| hr-5101 | 0.791 |
| hr-5108 | 0.552 |
| hr-5109 | 0.696 |
| hr-5125 | 0.709 |
| hr-5129 | 0.861 |
| hr-5135 | 0.579 |
| marketing-1024 | 0.631 |
| marketing-1030 | 0.891 |
| marketing-1040 | 0.658 |
| marketing-1055 | 0.686 |
| marketing-1080 | 0.989 |
| marketing-1087 | 0.944 |
| marketing-1128 | 0.902 |
| marketing-1138 | 1.060 |
| marketing-1190 | 0.613 |
| marketing-1204 | 0.569 |
| support-1404 | 0.790 |
| support-1409 | 0.891 |
| support-1419 | 0.600 |
| support-1468 | 0.775 |
| support-1514 | 0.600 |
| support-1518 | 0.794 |
| support-1530 | 0.566 |
| support-1549 | 0.687 |
| support-1594 | 0.811 |
| support-1597 | 0.692 |

**Gate.** Candidate solved 108, freehand 110 over 198 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.4119 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 0.569 | 0.892 | $0.2222 | $0.2965 |

**Excluded** (no final outcome):
- marketing-1128 candidate rep 5: errored, AgentSetupTimeoutError: Agent setup timed out after 360.0 seconds
- support-1518 candidate rep 5: errored, AgentSetupTimeoutError: Agent setup timed out after 360.0 seconds
- support-1518 v1 rep 5: errored, AgentSetupTimeoutError: Agent setup timed out after 360.0 seconds
