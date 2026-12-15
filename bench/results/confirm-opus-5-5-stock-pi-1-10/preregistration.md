# Pre-registration: confirm-{opus,sonnet}-5-5-stock-pi-1-10 and confirm-{opus,sonnet}-5-5-stock-pi-1-10-direct

Copy this file, fill in every field, and commit it before `ab --yes`. `ab` stores a copy and its hash with the plan.

- **Question.** On tasks no model run chose, does Pi 1.10.0 with Shellmode cost less than stock Pi 1.10.0 as users set it up (Pi's default, codemode, and MCP tools declared directly), without solving fewer?
- **Why we ask.** The README's comparison with stock Pi (`confirm-*-stock-pi`, commit 10ea22f) ran on Pi 1.8.0. Users now install Pi 1.10.0, released 2026-12-11, and what it changed reaches every arm:
  - Pi 1.9.0 cut the `codemode` tool's description to about a third, moved the tools scripts can call into a `codemode` system prompt section, added `api()` lookups, and set `codemode.inlineBudget` to 0. Pi 1.9.1 added a `model` section to every system prompt.
  - Pi 1.10.0 lists an MCP server that is still connecting as a pending namespace, and scripts no longer wait for servers before they start.
  - On Pi 1.10.0 Shellmode's first call to a connecting server failed with `unknown group`, and its prompt pointed the model at `api()`. Commits 65ebe97, 50a00ff, 7606a61, 8d365be and f1f9cbd fix that. The 1.8.0 result says nothing about this code.
- **Candidate.** Shellmode at chore/pi-1-10-0 = 4a9342ef1abf56bc1621fb554db742b7c6868739, packed as npm would publish it, default configuration. The model sees bash alone, and calls MCP tools as `shellmode <server> <tool> --flags`.
- **Baselines.** Pi 1.10.0 with no extension:
  - **default** (`pi:default`). No settings.json. The model sees read, bash, edit and write. Pi turns on its `codemode` tool when a task has an MCP server, and the model reaches the server's tools from codemode scripts.
  - **codemode** (`pi:codemode`). settings.json `{"defaultTools": ["+codemode"], "codemode": {"mode": "only"}}`. The model sees codemode alone and reaches every other tool from scripts. This is codemode's one-tool mode, the counterpart of Shellmode's one shell tool. The README names this arm "codemode (only mode)".
  - **direct** (`pi:direct`). Default, with `"exposure": "direct"` on each task MCP server in mcp.json. The model sees read, bash, edit, write and each MCP tool, declared like a built-in one.
- **Experiments.** Two per model, so four in all. Both use `--frozen bench/confirm.json --split confirm --tool-schemas plain --reps 3 -n 3`, with `--candidate 4a9342ef1abf56bc1621fb554db742b7c6868739`.
  - **E1**, `confirm-<model>-stock-pi-1-10`: `--baseline default=pi:default codemode=pi:codemode`, all three sources. 28 tasks, 252 runs.
  - **E2**, `confirm-<model>-stock-pi-1-10-direct`: `--baseline direct=pi:direct --sources automationbench`. 8 tasks, 48 runs.
  - E2 runs on AutomationBench alone because only its tasks have an MCP server. On a task without one, `pi:direct` writes the same files as `pi:default`, and the dry run below shows byte-identical first requests. So on the other 20 tasks a direct arm would repeat default.
- **Models.** claude-opus-5-5 and claude-sonnet-5-5. Every arm runs with Pi 1.10.0's defaults (thinking medium).
- **Tasks.** `bench/confirm.json` (sha256 38b111ae5103bf872eafa63a9ccaaf7cb8b94eb6897e04be3ead35dd97306957), pinned by `pin`, the same 28 tasks as the Pi 1.8.0 run. No model run of any arm chose or ordered them. How each source's tasks were drawn is in `bench/suite.toml` and the Pi 1.8.0 pre-registration (commit 5c72145).
- **Tool schemas.** AutomationBench runs its plain build, which requires only the parameters with no default, as a FastMCP server would. Upstream marks every parameter required, and Shellmode fills those in where stock Pi refuses the call. The plain build takes that edge away from Shellmode.
- **Harness.** Branch `chore/pi-1-10-0`, at the parent of the commit that adds this file. Against main 7bf76b0 it moves the agent arms to Pi 1.10.0 (the ShellBench judge stays on Pi 1.7.0, see Judge), points dry's stub at the Docker bridge gateway on Docker Engine for Linux, and checks codemode's reach to MCP servers as Pi 1.10.0 lists them. Only `dry` uses the stub; the runs reach api.anthropic.com.
- **Token.** The local Pi's Claude subscription OAuth token, copied to `~/.config/shellmode-bench/anthropic-token` by a timer every 20 minutes and refreshed when under 2 hours remain. Each run reads the file when it starts. A run that fails on an expired token is an infra error and is rerun.
- **What else differs between arms.** All of it is part of what each setup is. None of it is set by this bench.
  - Shellmode hides read, edit and write. Its shell output over 10 KiB or 256 lines is cut to its start and end, with the full output in a file. A tool's JSON result printed to the model is shown as a compact view.
  - Codemode scripts can filter a tool's result before the model reads it. A script's output has a limit of 10,000 tokens.
  - Direct's model reads each result as the server returned it, cut by Pi over 20 KiB.
- **Dry run.** No model calls, on Pi 1.10.0, one confirm task per source, `--tool-schemas plain`. All 12 agent jobs and the judge job PASS: 10 at commit 0b17623, and default's and codemode's AutomationBench jobs at 4a9342ef1abf56bc1621fb554db742b7c6868739, after the check learned how Pi 1.10.0 lists a connecting server. Every arm installed `pi-coding-agent@1.10.0`, and python3 and jq ran in every container. Default's and codemode's scripts reach the zapier server's tools (`api("mcp__zapier")` returns their declarations); Shellmode's `shellmode --list` lists them.

  First request, system prompt plus tools JSON, in chars:

  | task | Shellmode | default | codemode | direct |
  |---|---|---|---|---|
  | swe-rebench:HKUDS__nanobot-4129 | 8,365 | 11,520 | 12,453 | 11,520 |
  | shellbench:79115d-make-text-note | 2,869 | 6,024 | 6,957 | 6,024 |
  | automationbench:finance-4066 | 3,179 | 8,126 | 7,152 | 14,622 |

  - On the SWE-rebench and ShellBench tasks, default's and direct's first request bodies (system, tools, messages) are byte-identical (sha256 66e87f2c656a53c8… and 1843213716240b42…).
  - On finance-4066, Shellmode's first request lists the server as `- zapier` under a `codemode` section that points at `shellmode <group>`, has no `api(` and declares bash alone.
- **Run order.** The runs of a (task, rep) start together, up to 3 at once per experiment, and the arm that starts first rotates.
- **Concurrency.** One chain per model runs E1, then E2. The two chains run at once, at 3 runs each and 6 on the machine (16 cores, 30 GiB), as in the Pi 1.8.0 run. This is a stated deviation from the bench's limit of 3. Slow builds under 6 containers may run longer or time out (3,000 s, each task's own limit). The arms of a (task, rep) share that load, so it adds noise more than it favors an arm. The Sonnet chain starts 10 minutes after the Opus chain, so the two do not start six SWE-rebench containers in the same minute.
- **Cost.** About $160 and 8 to 9 hours, as the Pi 1.8.0 run on the same tasks.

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
- **Expected effect.** Written before any run. The Pi 1.8.0 run on these tasks gives these figures. Pi 1.10.0 shortened codemode's description, but the first requests above are within 150 chars of the 1.8.0 dry run's in every arm, so the figures should hold.
  - E1, all tasks: Opus R 0.957 against default and 0.947 against codemode, Sonnet 0.970 and 0.948, so most likely no difference at the 0.90 bar.
  - AutomationBench in E1: Opus 0.829 against default (gate 6 against 10) and 0.805 against codemode (gate failed, 6 against 11).
  - E2: Opus 0.685, Sonnet 0.606, a WIN on both.
  - All-task gates pass.
- **Noise floor.** No A/A has run on Pi 1.10.0 or on these tasks. The only A/A was held-out, Sonnet 5.5, Pi 1.7.0 (`aa-heldout-sonnet-5-5-20261206`, commit 10ea22f's tree): R = 1.062, p = 0.34, per-task log-ratio sd 0.277. Per source it was AutomationBench 0.13, ShellBench 0.07 and SWE-rebench 0.44. The sign-flip p comes from this run's own spread, so the rule does not rest on that A/A.
- **Stop rule.** Run every planned run once to a final outcome or give-up. No peeking, no early stop, no added reps.
- **Limits of the claim.**
  - One MCP tool server, AutomationBench's Zapier-style server. Linux containers. Claude models only. Pi 1.10.0.
  - Stock setups not run: MCP exposure `deferred` (tool_search), codemode in mode `on` on a task with no MCP server, and codemode with `inlineBudget` above 0.

## Judge

Fixed on 2026-12-05 for every experiment, as in `bench/preregistration.md`: claude-sonnet-5-5 at thinking high, in plain Pi 1.7.0, the same for every arm. It grades ShellBench only. SWE-rebench runs are graded by their tests, and AutomationBench runs by their rubric over the final world state. Judge cost is recorded separately and never enters R.

We compare per-task medians as log ratios, not round means or raw dollar differences.
