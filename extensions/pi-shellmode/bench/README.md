# Shellmode benchmarks

Compare the working tree with a Git ref or stock Pi on identical tasks. Start with the [results](#results) or follow the [shared setup and approval rules](../../../bench/README.md) to run a comparison.

Shellmode exposes `bash` to the model. The agent reaches MCP tools through `shellmode` inside bash. A dry run checks that each task's server and tools appear in the command listings.

## Files

- `suite.toml`: SWE-rebench, ShellBench, AutomationBench and Terminal-Bench, with each source's candidates, confirm rule and freeze quota.
- `pi_shellmode.py`: package-specific setup and dry-run checks.
- `frozen.json`: the tasks `freeze` picked for the `dev`, `heldout` and `long` splits. `confirm.json`: the confirm tasks `pin` wrote.
- `preregistration.md`: the template every A/B fills in first.
- `tests/`: the tests of the above, and the committed reports the harness must still reproduce.

## Commands

Run every command from the repo root as `uv run --project bench bench pi-shellmode <command>`. Each line below is the part after `bench`:

```sh
pi-shellmode fetch                      # ShellBench and AutomationBench task dirs
pi-shellmode oracle swe-rebench         # each task's reference solution passes (no model calls)
pi-shellmode oracle shellbench          # the judge is off, so this checks only that each reference solution runs
pi-shellmode oracle automationbench
pi-shellmode oracle terminal-bench
pi-shellmode dry --baseline main        # each arm against a local stub with a fake token (no model calls)
pi-shellmode calibrate --baseline main --model claude-sonnet-5-5   # prints the run count and time; add --yes to start
pi-shellmode freeze <calibration>       # keeps each source's quota in suite.toml, most reliably solved first, in frozen.json
pi-shellmode pin                        # pins the confirm tasks (no model run chose them) in confirm.json
pi-shellmode ab --frozen extensions/pi-shellmode/bench/confirm.json --split confirm --baseline pi:default --model claude-opus-5-5 --prereg <file>
pi-shellmode ab --baseline codemode=pi:codemode default=pi:default --model claude-sonnet-5-5 --split heldout --prereg <file>
pi-shellmode ab --baseline main --model claude-sonnet-5-5 --split heldout --tool-schemas plain --prereg <file>
pi-shellmode report --out <name>        # runs.jsonl and report.md, copied to results/<name>
pi-shellmode probe cap-tail --arms exp/cap-tail pi:default --tasks swe-rebench:apache__hugegraph-3037 swe-rebench:HKUDS__nanobot-4129 --reps 2 --model claude-opus-5-5 --reference confirm-opus-5-5-stock-pi-1-10 --yes
```

## Splits

- `dev`: for iterating. A dev win only earns a held-out run.
- `heldout`: 8 tasks each from SWE-rebench, ShellBench and AutomationBench. A win counts only here.
- `long`: two Terminal-Bench tasks of 1.5 to 5 expert hours.
- `confirm`: tasks no model run chose, by each source's confirm rule, pinned in `confirm.json`. A README claim counts only here.

## Rules

On top of the harness's rules:

- A win counts only on the held-out split, and a README claim only on the confirm split.
- The report judges all tasks, then each source alone. The pre-registration names the source the rule applies to and the ones that only guard against harm. By default all are primary, so every task counts. A change only a `shellmode` call can reach registers AutomationBench as primary, since only its tasks call it.

## Results

| Tasks | Sonnet 5.5 | Opus 5.5 |
|---|---|---|
| 40 AutomationBench tasks | [Report](results/ab-fresh-sonnet-5-5-all/report.md) | [Report](results/ab-fresh-opus-5-5-all/report.md) |
| 20 SWE-rebench and ShellBench tasks | [Report](results/ab-confirm-sonnet-5-5-code-freehand/report.md) | [Report](results/ab-confirm-opus-5-5-code-freehand/report.md) |
| #22's change: 40 new AutomationBench tasks | [Report](results/ab-fresh2-sonnet-5-5-issue-22/report.md) | [Report](results/ab-fresh2-opus-5-5-issue-22/report.md) |
| #22's change: the same 20 SWE-rebench and ShellBench tasks | [Report](results/ab-confirm-sonnet-5-5-issue-22/report.md) | [Report](results/ab-confirm-opus-5-5-issue-22/report.md) |
| Result footer: 40 more new AutomationBench tasks | [Report](results/ab-fresh3-sonnet-5-5-footer/report.md) | [Report](results/ab-fresh3-opus-5-5-footer/report.md) |
| Result footer: the same 20 SWE-rebench and ShellBench tasks | [Report](results/ab-confirm-sonnet-5-5-footer/report.md) | [Report](results/ab-confirm-opus-5-5-footer/report.md) |
| 2.0.0: 40 more new AutomationBench tasks | [Report](results/ab-fresh4-sonnet-5-5-v2/report.md) | [Report](results/ab-fresh4-opus-5-5-v2/report.md) |
| 2.0.0: the same 20 SWE-rebench and ShellBench tasks | [Report](results/ab-confirm-sonnet-5-5-v2/report.md) | [Report](results/ab-confirm-opus-5-5-v2/report.md) |

Both comparisons include Freehand, Pi defaults and Codemode. AutomationBench also includes direct MCP tools. The #22 runs test two lines added to the shell description against 1.0.0 (`v1`) and Freehand. The change made no difference on any comparison, except on Opus AutomationBench: R = 1.090 against v1, p = 0.006, just under the LOSS threshold. It did not ship. `v1` and Freehand are both baselines there, so their comparison with each other is not preregistered:

| `v1` against Freehand | Sonnet 5.5 | Opus 5.5 |
|---|---|---|
| 40 new AutomationBench tasks | R 0.757, p < 0.0001; solved 46 vs 39 | R 0.744, p < 0.0001; solved 64 vs 73, gate p 0.039 |
| 20 SWE-rebench and ShellBench tasks | R 1.179, p 0.003; solved 37 vs 33 | R 1.132, p 0.008; solved 52 vs 47 |

The Opus coding run had three runs cut short by a host suspend; see the [report](results/ab-confirm-opus-5-5-issue-22/report.md#deviation).

The footer runs test a line `[exit 0 · 0.3s · 2.1k chars]` at the end of each shell result, against 1.0.0 (`v1`) and Freehand. It did not make the model cap its reads (52% of Opus ShellBench commands capped, against v1's 57%), and it did not ship. Against v1: no difference on AutomationBench (R 1.011 Opus, 1.015 Sonnet). On the coding tasks, Opus cost more (R 1.075, p 0.022, under the LOSS threshold), and Sonnet's solved gate failed (30 vs 39, p 0.006), with its losses spread over four SWE-rebench tasks. Two Opus candidate runs were given up after three setup errors and are excluded. `v1` against Freehand, again not preregistered:

| `v1` against Freehand | Sonnet 5.5 | Opus 5.5 |
|---|---|---|
| 40 more new AutomationBench tasks | R 0.701, p < 0.0001; solved 49 vs 50 | R 0.755, p < 0.0001; solved 59 vs 63, gate p 0.145 |
| 20 SWE-rebench and ShellBench tasks | R 1.112, p 0.048; solved 39 vs 34 | R 1.108, p 0.016; solved 45 vs 47 |

The 2.0.0 runs test the shorter text of Shellmode's own output, with 5 reps on AutomationBench and 3 on the coding tasks:

| 2.0.0 against | Tasks | Sonnet 5.5 | Opus 5.5 |
|---|---|---|---|
| 1.0.0 | 40 new AutomationBench tasks | R 0.932, p 0.0008; solved 96 vs 92 | R 0.949, p 0.020; solved 108 vs 112 |
| 1.0.0 | 20 SWE-rebench and ShellBench tasks | R 0.977, p 0.38; solved 36 vs 37 | R 0.965, p 0.21; solved 45 vs 46 |
| Freehand | 40 new AutomationBench tasks | R 0.670, p < 0.0001; solved 96 vs 92 | R 0.723, p < 0.0001; solved 108 vs 110 |
| Freehand | 20 SWE-rebench and ShellBench tasks | R 1.106, p 0.034; solved 36 vs 31 | R 1.0996, p 0.0035; solved 45 vs 50 |

Every solved gate passes. By the preregistered rule, 2.0.0 against 1.0.0 is "cheaper, below the WIN threshold" on AutomationBench and no difference on the coding tasks. Against Freehand it is a WIN on AutomationBench on both models; on the coding tasks it is a LOSS on Sonnet and, on Opus, just under the LOSS threshold (1.0996 against 1.10).

The coding tasks were used in earlier experiments, so they are weaker evidence than new ones. The runs were stopped by request on 2026-12-22 from 12:18 to 22:16 KST; the 12 attempts then in progress started over. Three Opus AutomationBench runs were given up after three agent setup timeouts and are excluded: `marketing-1128` candidate rep 5, and `support-1518` candidate and v1 rep 5.

The five-way runs replaced the incomplete `ab-fresh-*-freehand` experiments; only their preregistrations remain. The coding experiments switched to rootless Docker mid-run, as recorded in their amendments.

[All results](results/) include the earlier held-out experiments.

The 0.3.0 confirm runs (`ab-confirm-*-modes-0-3-0*`), which the README does not cite, and the four Pi 1.10.0 confirm experiments stay off main: the former on the `bench/shellmode-vs-freehand` branch, the latter in the parent of 89b2286. `tests/fixtures/reports/` keeps three earlier reports with their `runs.jsonl`, and the tests check that the harness still renders each one as committed, besides its per-source tables.

Before the grading fix in `bench/pi_bench/grading.py`, a stale test report could be graded with the verifier's. Opus Shellmode runs 1 and 2 of `apache__hugegraph-3037` in `confirm-opus-5-5-stock-pi-1-10` graded no test for that reason and count as unsolved.
