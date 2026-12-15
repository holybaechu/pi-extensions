# confirm-opus-5-5-stock-pi-1-10-direct

ab on claude-opus-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas plain; arms: direct = pi:direct, candidate = 4a9342ef1abf56bc1621fb554db742b7c6868739 (4a9342ef1abf)

## Candidate against direct

**Primary.** R = 0.626 over 8 tasks (geomean of median candidate / median direct cost), two-sided sign-flip p = 0.0078 (exact).

| task | ratio |
|---|---|
| finance-4066 | 0.613 |
| hr-5058 | 0.574 |
| marketing-1135 | 0.613 |
| operations-1391 | 0.531 |
| sales-1116 | 0.636 |
| sales-4 | 0.774 |
| support-1410 | 0.603 |
| support-1574 | 0.695 |

**Gate.** Candidate solved 9, direct 7 over 24 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.9375 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median direct, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | direct cost per solved |
|---|---|---|---|---|
| all | 0.960 | 1.170 | $0.3793 | $0.7599 |
