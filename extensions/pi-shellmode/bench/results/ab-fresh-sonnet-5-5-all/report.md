# ab-fresh-sonnet-5-5-all

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: freehand = freehand (3a712af82a5a), default = pi:default, codemode = pi:codemode, direct = pi:direct, candidate = worktree (a58bc248003f)

| arm | runs | median peak prompt | edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|
| freehand | 0 | - | 0 | 0 | 0 | - |
| default | 120 | 14,542 | 0 | 0 | 0 | - |
| codemode | 120 | 14,532 | 0 | 0 | 0 | - |
| direct | 120 | 16,684 | 0 | 0 | 1 | - |
| candidate | 120 | 10,210 | 0 | 0 | 0 | - |

## Candidate against freehand

**Primary.** R = 0.755 over 40 tasks (geomean of median candidate / median freehand cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4001 | 0.917 |
| finance-4003 | 0.925 |
| finance-4021 | 0.791 |
| finance-4042 | 0.773 |
| finance-4045 | 0.744 |
| finance-4052 | 0.796 |
| finance-4087 | 0.714 |
| finance-4089 | 0.604 |
| hr-5009 | 0.852 |
| hr-5046 | 0.681 |
| hr-5054 | 0.648 |
| hr-5063 | 0.432 |
| hr-5066 | 0.762 |
| hr-5102 | 0.620 |
| hr-5114 | 0.999 |
| hr-5131 | 0.803 |
| marketing-1072 | 0.597 |
| marketing-1077 | 0.974 |
| marketing-1078 | 0.786 |
| marketing-1084 | 0.655 |
| marketing-1120 | 0.771 |
| marketing-1132 | 0.813 |
| marketing-1136 | 0.595 |
| marketing-1207 | 0.905 |
| operations-1202 | 0.728 |
| operations-1206 | 0.722 |
| operations-1208 | 0.753 |
| operations-1217 | 0.721 |
| operations-1326 | 0.884 |
| operations-1332 | 0.935 |
| operations-1347 | 0.805 |
| operations-1374 | 0.682 |
| sales-520 | 0.666 |
| support-1415 | 0.847 |
| support-1425 | 0.773 |
| support-1427 | 0.959 |
| support-1463 | 0.725 |
| support-1472 | 0.634 |
| support-1473 | 0.831 |
| support-1478 | 0.773 |

**Gate.** Candidate solved 32, freehand 33 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.5000 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median freehand, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | freehand cost per solved |
|---|---|---|---|---|
| all | 0.837 | 0.813 | $0.1668 | $0.2145 |

## Candidate against default

**Primary.** R = 0.748 over 40 tasks (geomean of median candidate / median default cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4001 | 0.759 |
| finance-4003 | 1.175 |
| finance-4021 | 0.712 |
| finance-4042 | 0.662 |
| finance-4045 | 0.695 |
| finance-4052 | 0.633 |
| finance-4087 | 0.719 |
| finance-4089 | 0.823 |
| hr-5009 | 0.836 |
| hr-5046 | 0.807 |
| hr-5054 | 0.946 |
| hr-5063 | 1.097 |
| hr-5066 | 0.739 |
| hr-5102 | 1.145 |
| hr-5114 | 0.708 |
| hr-5131 | 0.767 |
| marketing-1072 | 0.661 |
| marketing-1077 | 0.724 |
| marketing-1078 | 0.650 |
| marketing-1084 | 0.521 |
| marketing-1120 | 0.873 |
| marketing-1132 | 0.906 |
| marketing-1136 | 0.582 |
| marketing-1207 | 0.915 |
| operations-1202 | 0.706 |
| operations-1206 | 0.577 |
| operations-1208 | 0.792 |
| operations-1217 | 0.804 |
| operations-1326 | 0.849 |
| operations-1332 | 0.723 |
| operations-1347 | 0.523 |
| operations-1374 | 0.713 |
| sales-520 | 0.628 |
| support-1415 | 0.753 |
| support-1425 | 0.855 |
| support-1427 | 0.919 |
| support-1463 | 0.573 |
| support-1472 | 0.641 |
| support-1473 | 0.648 |
| support-1478 | 0.715 |

**Gate.** Candidate solved 32, default 37 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.1133 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median default, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |
|---|---|---|---|---|
| all | 0.897 | 0.938 | $0.1668 | $0.1988 |

## Candidate against codemode

**Primary.** R = 0.763 over 40 tasks (geomean of median candidate / median codemode cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4001 | 0.511 |
| finance-4003 | 1.220 |
| finance-4021 | 0.766 |
| finance-4042 | 0.830 |
| finance-4045 | 0.662 |
| finance-4052 | 0.914 |
| finance-4087 | 0.578 |
| finance-4089 | 0.602 |
| hr-5009 | 1.131 |
| hr-5046 | 0.747 |
| hr-5054 | 1.845 |
| hr-5063 | 1.690 |
| hr-5066 | 0.625 |
| hr-5102 | 0.938 |
| hr-5114 | 0.605 |
| hr-5131 | 0.987 |
| marketing-1072 | 0.703 |
| marketing-1077 | 0.652 |
| marketing-1078 | 0.801 |
| marketing-1084 | 0.514 |
| marketing-1120 | 0.778 |
| marketing-1132 | 0.940 |
| marketing-1136 | 0.590 |
| marketing-1207 | 0.819 |
| operations-1202 | 0.721 |
| operations-1206 | 0.430 |
| operations-1208 | 0.767 |
| operations-1217 | 0.722 |
| operations-1326 | 0.810 |
| operations-1332 | 0.845 |
| operations-1347 | 0.547 |
| operations-1374 | 0.800 |
| sales-520 | 0.614 |
| support-1415 | 0.772 |
| support-1425 | 0.795 |
| support-1427 | 0.851 |
| support-1463 | 0.730 |
| support-1472 | 0.714 |
| support-1473 | 0.644 |
| support-1478 | 0.697 |

**Gate.** Candidate solved 32, codemode 28 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9102 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median codemode, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | codemode cost per solved |
|---|---|---|---|---|
| all | 0.958 | 0.930 | $0.1668 | $0.2591 |

## Candidate against direct

**Primary.** R = 0.518 over 40 tasks (geomean of median candidate / median direct cost), two-sided sign-flip p = 0.0000.

| task | ratio |
|---|---|
| finance-4001 | 0.604 |
| finance-4003 | 0.494 |
| finance-4021 | 0.419 |
| finance-4042 | 0.490 |
| finance-4045 | 0.555 |
| finance-4052 | 0.503 |
| finance-4087 | 0.541 |
| finance-4089 | 0.483 |
| hr-5009 | 0.668 |
| hr-5046 | 0.705 |
| hr-5054 | 0.607 |
| hr-5063 | 0.772 |
| hr-5066 | 0.742 |
| hr-5102 | 0.702 |
| hr-5114 | 0.565 |
| hr-5131 | 0.663 |
| marketing-1072 | 0.681 |
| marketing-1077 | 0.505 |
| marketing-1078 | 0.666 |
| marketing-1084 | 0.545 |
| marketing-1120 | 0.413 |
| marketing-1132 | 0.494 |
| marketing-1136 | 0.605 |
| marketing-1207 | 0.577 |
| operations-1202 | 0.459 |
| operations-1206 | 0.454 |
| operations-1208 | 0.554 |
| operations-1217 | 0.551 |
| operations-1326 | 0.556 |
| operations-1332 | 0.556 |
| operations-1347 | 0.371 |
| operations-1374 | 0.541 |
| sales-520 | 0.478 |
| support-1415 | 0.349 |
| support-1425 | 0.269 |
| support-1427 | 0.389 |
| support-1463 | 0.351 |
| support-1472 | 0.446 |
| support-1473 | 0.467 |
| support-1478 | 0.441 |

**Gate.** Candidate solved 32, direct 36 over 120 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.2120 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median direct, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | direct cost per solved |
|---|---|---|---|---|
| all | 0.714 | 1.235 | $0.1668 | $0.3065 |
