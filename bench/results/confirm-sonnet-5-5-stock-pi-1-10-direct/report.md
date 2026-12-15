# confirm-sonnet-5-5-stock-pi-1-10-direct

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas plain; arms: direct = pi:direct, candidate = 4a9342ef1abf56bc1621fb554db742b7c6868739 (4a9342ef1abf)

## Candidate against direct

**Primary.** R = 0.631 over 8 tasks (geomean of median candidate / median direct cost), two-sided sign-flip p = 0.0078 (exact).

| task | ratio |
|---|---|
| finance-4066 | 0.696 |
| hr-5058 | 0.692 |
| marketing-1135 | 0.854 |
| operations-1391 | 0.640 |
| sales-1116 | 0.541 |
| sales-4 | 0.518 |
| support-1410 | 0.521 |
| support-1574 | 0.656 |

**Gate.** Candidate solved 6, direct 7 over 24 (task, rep) pairs graded in both arms; one-sided exact sign test p = 0.5000 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median direct, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | direct cost per solved |
|---|---|---|---|---|
| all | 0.900 | 1.298 | $0.1813 | $0.2412 |
