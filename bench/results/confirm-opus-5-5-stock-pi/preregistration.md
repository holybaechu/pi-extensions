# Pre-registration: confirm-{opus,sonnet}-5-5-stock-pi and confirm-{opus,sonnet}-5-5-stock-pi-direct

Copy this file, fill in every field, and commit it before `ab --yes`. `ab` stores a copy and its hash with the plan.

- **Question.** On tasks no model run chose, does Pi with Shellmode cost less than stock Pi as users set it up (Pi's default, codemode, and MCP tools declared directly), without solving fewer?
- **Why we ask.** The README will publish this result. Every earlier comparison with stock Pi ran on the held-out split, and that split cannot carry a public claim.
  - `bench/frozen.json` kept tasks Shellmode solved in calibration runs, and Shellmode changes were kept or dropped by A/Bs on the held-out split.
  - The compact view of tool results (PR #18) was written against the held-out AutomationBench tasks' results.
  - Those runs used Pi 1.7.0. Users now install Pi 1.8.0, released 2026-12-03.
- **Candidate.** Shellmode at main = 991f1b073f2f05356d92ccec8da36432c9253a2a, packed as npm would publish it, default configuration. The model sees bash alone, and calls MCP tools as `shellmode <server> <tool> --flags`.
- **Baselines.** Pi 1.8.0 with no extension:
  - **default** (`pi:default`). No settings.json. The model sees read, bash, edit and write. Pi turns on its `codemode` tool when a task has an MCP server, and the model reaches the server's tools from codemode scripts.
  - **codemode** (`pi:codemode`). settings.json `{"defaultTools": ["+codemode"], "codemode": {"mode": "only"}}`. The model sees codemode alone and reaches every other tool from scripts. This is codemode's one-tool mode, the counterpart of Shellmode's one shell tool. Pi's docs enable codemode with `{"defaultTools": ["+codemode"]}` alone, which is mode `on`: codemode beside read, bash, edit and write. On a task with an MCP server, `pi:default` already runs codemode in mode `on`. On the held-out A/B/C, `only` cost about what default did (Opus R 0.953, Sonnet 1.000, codemode / default over 24 tasks), so `only` is not known to be codemode's cheapest mode. The README names this arm "codemode (only mode)".
  - **direct** (`pi:direct`). Default, with `"exposure": "direct"` on each task MCP server in mcp.json. The model sees read, bash, edit, write and each MCP tool, declared like a built-in one.
- **Experiments.** Two per model, so four in all. Both use `--frozen bench/confirm.json --split confirm --tool-schemas plain --reps 3 -n 3`, with `--candidate 991f1b073f2f05356d92ccec8da36432c9253a2a`.
  - **E1**, `confirm-<model>-stock-pi`: `--baseline default=pi:default codemode=pi:codemode`, all three sources. 28 tasks, 252 runs.
  - **E2**, `confirm-<model>-stock-pi-direct`: `--baseline direct=pi:direct --sources automationbench`. 8 tasks, 48 runs.
  - E2 runs on AutomationBench alone because only its tasks have an MCP server. On a task without one, `pi:direct` writes the same files as `pi:default`, and the dry run below shows byte-identical first requests. So on the other 20 tasks a direct arm would repeat default.
- **Models.** claude-opus-5-5 and claude-sonnet-5-5. Every arm runs with Pi 1.8.0's defaults (thinking medium).
- **Tasks.** `bench/confirm.json` (sha256 e83c3bc957e3f7d0731a654dcff26a9e7544cef830d94e8a591a6ef02faaa1c2), pinned by `pin`. No model run of any arm chose or ordered them.
  - SWE-rebench, 8: the seeded order of suite.toml continued past the 24 candidates, taking the first 8 whose oracle passes and whose instruction has no telltale.
  - AutomationBench, 8: each domain's seeded shuffle continued past its candidates, taken round-robin over a seeded domain order (`generate.py pick_confirm()`). The oracles of all 8 pass on the plain build.
  - ShellBench, 12: every candidate. The public set has 20 tasks, each a candidate or excluded for a reason that holds for any agent, so there are none left to draw.
    - 8 of the 12 are held-out tasks. Earlier A/Bs kept or dropped Shellmode changes that do reach them: hiding read, edit and write (kept), a system prompt (dropped) and an output cap (dropped). No ShellBench run called `shellmode`.
    - The other 4 are the candidates Shellmode's Sonnet calibration solved least, which is why the freeze left them out of held-out: 3b2664 0 of 6, 79115d 0 of 6, a2439e 0 of 6, bb5136 1 of 6.
- **Tool schemas.** AutomationBench runs its plain build, which requires only the parameters with no default, as a FastMCP server would. Upstream marks every parameter required, and Shellmode fills those in where stock Pi refuses the call. The plain build takes that edge away from Shellmode.
- **Harness.** Branch `chore/prepare-fair-benchmark`, from main 991f1b0, at the parent of the commit that adds this file. It does three things:
  - brings the confirm draw over from `feat/draw-confirm-benchmark-tasks`;
  - moves the agent arms to Pi 1.8.0, while the ShellBench judge stays on Pi 1.7.0 (see Judge);
  - counts cache warming in a run's cost. Pi keeps the prompt cache warm while a long tool call runs, a default since before 1.7.0, and logs each warming call as a `usage` entry. Harbor's Pi adapter summed only messages, compactions and branch summaries. In the held-out A/B/C those calls were 0.1 to 2.4% of an arm's SWE-rebench cost, and most in Shellmode's arm on Opus (2.4%, against 0.7% and 0.9%), so leaving them out favored Shellmode slightly.

  The runs go from that branch's own worktree, which nothing else checks out.
- **What else differs between arms.** All of it is part of what each setup is. None of it is set by this bench.
  - Shellmode hides read, edit and write. Its shell output over 10 KiB or 256 lines is cut to its start and end, with the full output in a file. A tool's JSON result printed to the model is shown as a compact view.
  - Codemode scripts can filter a tool's result before the model reads it. A script's output has a limit of 10,000 tokens.
  - Direct's model reads each result as the server returned it, cut by Pi over 20 KiB.
- **Dry run.** No model calls, on Pi 1.8.0, one confirm task per source, `--tool-schemas plain`, at the harness commit above. All 15 agent jobs PASS. Every arm installed `pi-coding-agent@1.8.0`, and python3 and jq ran in every container. The judge job failed once when its Node download from nodejs.org broke off (a TLS error inside the judge's own install), and passed on a judge-only rerun: Pi 1.7.0, claude-sonnet-5-5, thinking high, 3 requests. In the runs, such an infra error is retried like any other.

  First request, system prompt plus tools JSON, in chars:

  | task | Shellmode | default | codemode | direct |
  |---|---|---|---|---|
  | swe-rebench:HKUDS__nanobot-4129 | 8,254 | 11,409 | 12,595 | 11,409 |
  | shellbench:79115d-make-text-note | 2,758 | 5,913 | 7,099 | 5,913 |
  | automationbench:finance-4066 | 3,075 | 8,254 | 7,264 | 14,511 |

  - On the SWE-rebench and ShellBench tasks, default's and direct's first request bodies are byte-identical (sha256 32fb67106a61c481… and 2b587d99e0fc1039…). Their second requests differ only in the probe's own output, the container's hostname and session file.
  - A sweep of the other 25 tasks in two arms found telltale words on 3 SWE-rebench tasks, in both arms: kubernetes-sigs__kueue-11619 ("experimental", a path in AGENTS.md), fallow-rs__fallow-824 ("benchmarks/" paths in AGENTS.md), and harbor-framework__harbor-1764 (the repository is Harbor, a framework for evaluating agents). The words come from each repository's own files, and every arm sees the same files. The tasks stay in, as the draw chose them.
- **Run order.** The runs of a (task, rep) start together, up to 3 at once per experiment, and the arm that starts first rotates.
- **Concurrency.** One chain per model runs E1, then E2. The two chains run at once, at 3 runs each and 6 on the machine, as on 2026-12-08. This is a stated deviation from the bench's limit of 3. The confirm SWE-rebench tasks never went through the 900 s agent-time cap that calibration applied to the candidates, and slow builds under 6 containers may run longer or time out (3,000 s, each task's own limit). The arms of a (task, rep) share that load, so it adds noise more than it favors an arm. `confirm.json` lists the SWE-rebench tasks first, so the Sonnet chain starts 10 minutes after the Opus chain, and the two do not start six SWE-rebench containers in the same minute.
- **Cost.** About $160, from the held-out A/B/C's mean cost per run of each source: Opus about $69 for agents and $28 for the ShellBench judge, Sonnet about $23 and $28, and E2 about $8 on Opus and $3.5 on Sonnet. The confirm SWE-rebench tasks may cost more. About 8 to 9 hours by the held-out runs' recorded wall time; `ab` plans 15.6 h for E1 and 1.6 h for E2 by its rough per-source figures.

## Decision

There are six comparisons: the candidate against default and against codemode in E1, and against direct in E2, on each model.

- **Primary statistic.** For each comparison, R = geometric mean over tasks of (median candidate cost / median baseline cost). E1's R runs over all 28 tasks, and E2's over its 8. The p-value comes from a two-sided paired sign-flip test on the per-task log ratios, exact for 20 tasks or fewer, otherwise 50,000 random flips.
- **Rule per comparison.**
  - WIN if R ≤ 0.90 and p < 0.05.
  - LOSS if R ≥ 1.10 and p < 0.05.
  - Otherwise no difference.
- **Sources.** In E1 all three sources are primary, so the rule and the gate cover every task. E2 has AutomationBench alone.
- **Solved gate per comparison.** As in `bench/preregistration.md`. Pair each (task, rep) graded in both arms. The gate FAILS when the exact one-sided sign test gives p < 0.05 that the candidate solves fewer. In the report's verdict, a WIN that fails the gate is a LOSS.
- **Rounding.** The rule reads R and p as `report.md` prints them, R to 3 decimals and p to 4.
- **By source.** In E1 the report applies the same rule and gate to each source's tasks alone. These are secondary. They may carry a README claim only as follows.
- **README.** The README shows, whatever the result:
  - for each model, R against default and codemode over all tasks and over each source, from E1;
  - for each model, R against direct over AutomationBench, from E2. Direct has no other cell: elsewhere it sends what default sends. Its cells are never combined with E1's runs;
  - solved runs per arm, with E1's and E2's candidate counts apart;
  - a link to the four reports.

  Its words follow the rule:
  - Cost words come from R and p alone. "Costs less" needs R ≤ 0.90 and p < 0.05, and "costs more" needs R ≥ 1.10 and p < 0.05. Anything else is "no measurable difference", never "the same", and is given with its R and its task count.
  - Solve words come from the gate alone. A failed gate is "solves fewer", whatever R is. A cost that is less beside a failed gate is "costs less but solves fewer", never a win. A passing gate is "no measurable drop in solved runs", given with the solved counts, never "the same" or "solves more".
  - Prose states only a verdict that holds on both models. A verdict on one model, a win or a loss alike, appears in the table and its notes, not in prose.
  - Prose that states a by-source verdict also states the all-tasks verdict and the other sources' R.
  - "On MCP tool tasks" means AutomationBench, which is one tool server.
  - There is no other multiplicity correction.
- **Power.** The two kinds of result are not equally easy to show. With 8 tasks and the held-out spread, a true R of 0.75 on AutomationBench almost always reads as a WIN, while a true R of 1.20 on SWE-rebench (log-ratio sd 0.44) reads as a LOSS on both models only a few times in a hundred. So the README gives every source's R beside its verdict, and a source's "no measurable difference" is not evidence that the costs match.
- **Secondary (reported, no claim).** For each comparison: agent time and turns as per-task ratios, and cost per solved run. E2's candidate runs repeat E1's AutomationBench candidate runs, and their per-task medians are compared as a consistency check.
- **Manipulation check (reported, no decision).** From each run's trajectory, the tools the model called per arm.
  - Shellmode calls bash alone. Default calls read, bash, edit, write and codemode. Codemode calls codemode. Direct calls read, bash, edit, write and `mcp__zapier__` tools.
  - Any run outside its arm's set is listed. A held-out codemode run once called write directly.
  - The audit also counts Shellmode's `shellmode` calls per source.
- **Exclusions and reruns.** As in `bench/preregistration.md`.
  - The runner reruns limits, watchdog kills and infra errors on its own. After 3 errors a run is given up, then excluded and listed.
  - An agent timeout counts as unsolved, with its cost.
  - A task without a graded run with a recorded cost in both arms of a comparison drops out of that comparison's R. Its runs still count in the gate.
  - Nothing else is rerun or dropped.
- **Expected effect.** Written before any run. On the held-out split, the A/B/C, Run Y (plain schemas, direct) and Run X (compact view) give these figures. Held-out was chosen with Shellmode's help, so the real figures may be closer to 1.
  - AutomationBench: R about 0.65 to 0.75 against default and codemode, and about 0.58 to 0.65 against direct.
  - ShellBench: about 1.0. Shellmode's first request is about 3,000 chars smaller, but its section does not reach these tasks.
  - SWE-rebench: 1.1 to 1.25, dearer. On the held-out split, against codemode it was a LOSS on both models (Opus R 1.246, p 0.0234; Sonnet 1.230, p 0.0078), and against default 1.100 (p 0.30) and 1.215 (p 0.10). A LOSS against codemode is likely again. The cost comes from longer runs.
  - All tasks: about 0.93, so most likely no difference at the 0.90 bar.
  - Gates pass.
- **Noise floor.** No A/A has run on Pi 1.8.0 or on these tasks. The only A/A was held-out, Sonnet 5.5, Pi 1.7.0 (`bench/results/aa-heldout-sonnet-5-5-20261206`): R = 1.062, p = 0.34, per-task log-ratio sd 0.277. Per source it was AutomationBench 0.13, ShellBench 0.07 and SWE-rebench 0.44. The sign-flip p comes from this run's own spread, so the rule does not rest on that A/A.
- **Stop rule.** Run every planned run once to a final outcome or give-up. No peeking, no early stop, no added reps.
- **Limits of the claim.**
  - One MCP tool server, AutomationBench's Zapier-style server. Linux containers. Claude models only. Pi 1.8.0.
  - Stock setups not run: MCP exposure `deferred` (tool_search), and codemode in mode `on` on a task with no MCP server.
  - The `[Unreleased]` section of Pi's changelog (github.com/earendil-works/pi, packages/coding-agent/CHANGELOG.md, read 2026-12-09) cuts the codemode tool's description to about a third and sets `codemode.inlineBudget` to 0, so the codemode comparison may change with Pi's next release.

## Judge

Fixed on 2026-12-05 for every experiment, as in `bench/preregistration.md`: claude-sonnet-5-5 at thinking high, in plain Pi 1.7.0, the same for every arm. It grades ShellBench only. SWE-rebench runs are graded by their tests, and AutomationBench runs by their rubric over the final world state. Judge cost is recorded separately and never enters R.

We compare per-task medians as log ratios, not round means or raw dollar differences.
