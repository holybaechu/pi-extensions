# confirm-opus-5-5-stock-pi-direct

ab on claude-opus-5-5; judge claude-sonnet-5-5; AutomationBench tool schemas plain; arms: direct = pi:direct, candidate = 991f1b073f2f05356d92ccec8da36432c9253a2a (991f1b073f2f)

## Candidate against direct

**Primary.** R = 0.685 over 8 tasks (geomean of median candidate / median direct cost), two-sided sign-flip p = 0.0078 (exact).

| task | ratio |
|---|---|
| finance-4066 | 0.949 |
| hr-5058 | 0.548 |
| marketing-1135 | 0.733 |
| operations-1391 | 0.625 |
| sales-1116 | 0.550 |
| sales-4 | 0.748 |
| support-1410 | 0.604 |
| support-1574 | 0.817 |

**Gate.** Candidate solved 11, direct 8 over 24 (task, rep) pairs graded in both arms; one-sided exact sign test p = 1.0000 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median direct, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | direct cost per solved |
|---|---|---|---|---|
| all | 0.940 | 1.212 | $0.3154 | $0.6454 |
