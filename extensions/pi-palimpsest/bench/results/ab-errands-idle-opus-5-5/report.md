# ab-errands-idle-opus-5-5

ab on claude-opus-5-5; judge claude-sonnet-5-5; arms: baseline = pi:default, candidate = worktree (edcbe9a0bc8c)

| arm | runs | median peak prompt | edits | rewritten after edits | undos | request errors | handoff ok / missing / malformed |
|---|---|---|---|---|---|---|---|
| baseline | 6 | 142,496 | 0 | 0 | 0 | 0 | - |
| candidate | 6 | 55,266 | 38 | 180,196 | 0 | 0 | - |

**Primary.** R = 0.572 over 2 tasks (geomean of median candidate / median baseline cost), two-sided sign-flip p = 0.5000 (exact).

| task | ratio |
|---|---|
| home-admin | 0.659 |
| side-projects | 0.496 |

**Gate.** Candidate solved 6, baseline 6 over 6 (task, rep) pairs graded in both arms; one-sided exact sign test p = 1.0000 that the candidate solves fewer: PASS.

**Secondary, not part of the rule.** Agent time and turns are the geomean over tasks of median candidate / median baseline, as R is for cost. Cost per solved run is an arm's agent cost over its solved runs.

| source | agent time ratio | turns ratio | candidate cost per solved | baseline cost per solved |
|---|---|---|---|---|
| all | 1.001 | 0.987 | $2.2246 | $4.1095 |
