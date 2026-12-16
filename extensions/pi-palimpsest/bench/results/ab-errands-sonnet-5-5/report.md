# ab-errands-sonnet-5-5

ab on claude-sonnet-5-5; judge claude-sonnet-5-5; arms: baseline = pi:default, candidate = worktree (1ef11f07695d)

| arm | runs | median peak prompt | edits | undos | request errors | probe ok / missing / malformed |
|---|---|---|---|---|---|---|
| baseline | 6 | 107,346 | 0 | 0 | 0 | - |
| candidate | 6 | 42,396 | 48 | 0 | 0 | - |

**Primary.** R = 0.838 over 2 tasks (geomean of median candidate / median baseline cost), two-sided sign-flip p = 0.5000 (exact).

| task | ratio |
|---|---|
| home-admin | 0.886 |
| side-projects | 0.793 |

**Gate.** Candidate solved 6, baseline 4 over 6 (task, rep) pairs graded in both arms; one-sided exact sign test p = 1.0000 that the candidate solves fewer: PASS.
