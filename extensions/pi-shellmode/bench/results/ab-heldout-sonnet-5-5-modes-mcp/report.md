# ab-heldout-sonnet-5-5-modes-mcp

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas upstream; arms: codemode = pi:codemode, default = pi:default, direct = pi:direct, candidate = worktree (1eb58760add2)

| arm | runs | median peak prompt | edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|
| codemode | 24 | 19,753 | 0 | 0 | 0 | - |
| default | 24 | 18,454 | 0 | 0 | 0 | - |
| direct | 24 | 23,808 | 0 | 0 | 0 | - |
| candidate | 24 | 12,320 | 0 | 0 | 0 | - |

## Candidate against codemode

**Primary.** R = 0.659 over 8 tasks (geomean of median candidate / median codemode cost), two-sided sign-flip p = 0.0078 (exact).

| task | ratio |
|---|---|
| finance-4035 | 0.706 |
| finance-4060 | 0.485 |
| operations-1263 | 0.750 |
| operations-1398 | 0.749 |
| sales-503 | 0.652 |
| support-1423 | 0.593 |
| support-1481 | 0.665 |
| support-1580 | 0.723 |

**Gate.** Candidate solved 18, codemode 15 over 24 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9688 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median codemode, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | codemode cost per solved |
|---|---|---|---|---|
| all | 0.754 | 0.844 | $0.0678 | $0.1228 |

## Candidate against default

**Primary.** R = 0.708 over 8 tasks (geomean of median candidate / median default cost), two-sided sign-flip p = 0.0234 (exact).

| task | ratio |
|---|---|
| finance-4035 | 1.131 |
| finance-4060 | 0.491 |
| operations-1263 | 0.850 |
| operations-1398 | 0.921 |
| sales-503 | 0.651 |
| support-1423 | 0.550 |
| support-1481 | 0.671 |
| support-1580 | 0.603 |

**Gate.** Candidate solved 18, default 18 over 24 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.6562 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median default, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | default cost per solved |
|---|---|---|---|---|
| all | 0.789 | 0.920 | $0.0678 | $0.1020 |

## Candidate against direct

**Primary.** R = 0.427 over 8 tasks (geomean of median candidate / median direct cost), two-sided sign-flip p = 0.0078 (exact).

| task | ratio |
|---|---|
| finance-4035 | 0.491 |
| finance-4060 | 0.561 |
| operations-1263 | 0.424 |
| operations-1398 | 0.414 |
| sales-503 | 0.503 |
| support-1423 | 0.363 |
| support-1481 | 0.353 |
| support-1580 | 0.357 |

**Gate.** Candidate solved 18, direct 17 over 24 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.7461 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median direct, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | direct cost per solved |
|---|---|---|---|---|
| all | 0.568 | 1.180 | $0.0678 | $0.1724 |
