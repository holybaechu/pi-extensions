# ab-fresh3-opus-5-5-footer

ab on claude-opus-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: v1 = pi-shellmode@1.0.0 (8a1f18e8ab4e), freehand = freehand (3a712af82a5a), candidate = worktree (4b7ab0f5861e)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| v1 | 120 | 13,273 | 0 | 0 | 0 | 0 | - |
| freehand | 0 | - | 0 | 0 | 0 | 0 | - |
| candidate | 120 | 12,670 | 0 | 0 | 0 | 0 | - |

## Candidate against v1

**Primary.** R = 1.011 over 40 tasks (geomean of median candidate / median v1 cost), two-sided sign-flip p = 0.6375.

| task | ratio |
|---|---|
| finance-4010 | 1.008 |
| finance-4013 | 1.256 |
| finance-4023 | 1.035 |
| finance-4053 | 1.000 |
| finance-4054 | 1.089 |
| finance-4056 | 1.228 |
| finance-4057 | 0.939 |
| finance-4070 | 0.987 |
| finance-4096 | 0.861 |
| finance-4097 | 1.005 |
| hr-5039 | 1.312 |
| hr-5070 | 1.232 |
| hr-5074 | 1.324 |
| hr-5079 | 1.062 |
| hr-5096 | 0.903 |
| hr-5099 | 0.885 |
| hr-5104 | 0.701 |
| hr-5110 | 0.780 |
| hr-5116 | 1.288 |
| hr-5130 | 0.804 |
| marketing-1003 | 1.213 |
| marketing-1006 | 0.991 |
| marketing-1041 | 1.006 |
| marketing-1063 | 0.970 |
| marketing-1090 | 0.926 |
| marketing-1099 | 0.921 |
| marketing-1194 | 1.178 |
| marketing-1196 | 0.870 |
| marketing-1202 | 0.976 |
| marketing-1609 | 1.081 |
| support-1414 | 1.080 |
| support-1458 | 1.006 |
| support-1489 | 1.081 |
| support-1495 | 1.044 |
| support-1509 | 0.957 |
| support-1527 | 1.001 |
| support-1529 | 1.124 |
| support-1571 | 0.820 |
| support-1579 | 0.949 |
| support-1587 | 0.969 |

**Gate.** Candidate solved 62, v1 59 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9688 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median v1, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | v1 cost per solved |
|---|---|---|---|---|
| all | 1.010 | 1.006 | $0.2584 | $0.2677 |

## Candidate against freehand

**Primary.** R = 0.763 over 40 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4010 | 0.614 |
| finance-4013 | 0.879 |
| finance-4023 | 0.726 |
| finance-4053 | 0.686 |
| finance-4054 | 0.794 |
| finance-4056 | 0.890 |
| finance-4057 | 0.662 |
| finance-4070 | 0.700 |
| finance-4096 | 0.961 |
| finance-4097 | 0.726 |
| hr-5039 | 0.946 |
| hr-5070 | 0.809 |
| hr-5074 | 1.207 |
| hr-5079 | 0.866 |
| hr-5096 | 0.754 |
| hr-5099 | 0.734 |
| hr-5104 | 0.535 |
| hr-5110 | 0.643 |
| hr-5116 | 0.884 |
| hr-5130 | 0.648 |
| marketing-1003 | 1.191 |
| marketing-1006 | 0.878 |
| marketing-1041 | 0.674 |
| marketing-1063 | 0.711 |
| marketing-1090 | 0.633 |
| marketing-1099 | 0.775 |
| marketing-1194 | 0.827 |
| marketing-1196 | 0.623 |
| marketing-1202 | 0.753 |
| marketing-1609 | 0.865 |
| support-1414 | 0.714 |
| support-1458 | 0.936 |
| support-1489 | 0.688 |
| support-1495 | 0.615 |
| support-1509 | 0.665 |
| support-1527 | 0.703 |
| support-1529 | 0.864 |
| support-1571 | 0.618 |
| support-1579 | 0.781 |
| support-1587 | 0.834 |

**Gate.** Candidate solved 62, freehand 63 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.5000 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 0.709 | 0.898 | $0.2584 | $0.3288 |
