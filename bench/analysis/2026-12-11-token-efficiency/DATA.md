# Shared brief: token efficiency of Shellmode on coding tasks (edge3)

Read this whole file before you start.

## The question

pi-shellmode is an extension for the Pi coding agent (`@earendil-works/pi-coding-agent`). With it the model is shown one tool, its shell (`bash`), and edits files with shell commands. Tools from other extensions and MCP servers become `shellmode <server> <tool> --flags` commands inside that shell.

A pre-registered benchmark just finished (600 runs). On coding tasks Shellmode costs the same as stock Pi. The owner asks:

> What can we change to improve token efficiency while solving equal or more tasks? Big architectural changes are very welcome, but pi-shellmode is only for improving tool calling for agents. Focus on coding performance; performance on MCP tasks is also welcome.

"Token efficiency" here means dollars per run (and per solved run) at Anthropic's prices, which is what the benchmark scores.

## Scope rule for ideas

Tag every idea `in-scope`, `gray` or `out-of-scope`. Keep all three kinds, but size the in-scope ones most carefully.

- **In scope (the tool-calling layer):** which tools the model is shown; the shell tool's description and Shellmode's own prompt text; the `shellmode` command's grammar, `--list` and `--help` output; how a tool result or a shell command's output is printed, cut, stored, deduplicated or digested by deterministic code; new `shellmode` subcommands that wrap existing tools or the shell (a view or edit command, for instance); state the extension keeps during a session (what it already showed, which files were read); hooks before and after a tool call; batching or parallel calls; shell session behaviour (working directory, environment).
- **Gray:** rewriting Pi's own system prompt; general helpers that are not about calling tools (document converters, repository maps); anything that needs an extra model call (sub-agents, an "apply" model); changing the model or its thinking level.
- **Out of scope:** changing the tasks, the benchmark, the model provider, or Pi itself.

## Arms and experiments

- `candidate` = Pi 1.8.0 + Shellmode at main 991f1b0. The model sees `bash` only. Shell output over 10 KiB or 256 lines is cut to its start and end, with the full output saved to a file. A tool's JSON result is printed as a compact view.
- `default` = stock Pi 1.8.0: `read`, `bash`, `edit`, `write`; plus `codemode` when the task has an MCP server.
- `codemode` = stock Pi with only the `codemode` tool (JavaScript scripts that call `tools.read/bash/edit/write/...`).
- `direct` = stock Pi with each MCP tool declared as its own tool. Only in the `-direct` experiments.
- E1 experiments: `confirm-opus-5-5-stock-pi`, `confirm-sonnet-5-5-stock-pi` — candidate, default, codemode on 28 tasks x 3 reps: 8 SWE-rebench (real repository bug fixes, graded by tests), 12 ShellBench (office-style file tasks with a written deliverable, graded by an LLM judge), 8 AutomationBench (MCP tool tasks on one Zapier-style server, graded by assertions).
- E2 experiments: `confirm-*-stock-pi-direct` — candidate and direct on the 8 AutomationBench tasks x 3 reps.
- "Coding tasks" = SWE-rebench + ShellBench (20 tasks). Thinking level is Pi's default (medium) everywhere.

## Prices (per million tokens)

| | output | cache write | cache read | uncached input |
|---|---|---|---|---|
| Opus 5.5 | $20 | $5 | $0.20 | $4 |
| Sonnet 5.5 | $10 | $2.50 | $0.10 | $2 |

So one output token costs 4 cache-write tokens or 100 cache-read tokens. Every token of a tool result is written to the cache once (cache write) and re-read on every later turn (cache read). About 2.4 characters per token in tool results (estimate; measure it yourself if your result depends on it).

## Results so far

R = geometric mean over tasks of (median Shellmode cost / median baseline cost). None of the coding cells is significant.

| | Opus R vs default | Opus R vs codemode | Sonnet R vs default | Sonnet R vs codemode |
|---|---|---|---|---|
| SWE-rebench (8) | 1.005 | 0.992 | 1.070 | 0.976 |
| ShellBench (12) | 1.020 | 1.022 | 1.005 | 1.040 |
| AutomationBench (8) | 0.829 | 0.805 | 0.832 | 0.800 |
| AutomationBench vs direct | 0.685 | | 0.606 | |

Solved runs (E1): Opus candidate 52/84, default 55, codemode 52. Sonnet 43, 41, 41. On Opus AutomationBench the candidate solved 6/24 against codemode's 11 (E1) but 11/24 in E2 on the same tasks.

Per-run means (E1):

| model | source | arm | $/run | turns | calls | out tok | cache-write tok | cache-read tok | result chars | thinking chars | agent sec |
|---|---|---|---|---|---|---|---|---|---|---|---|
| opus | swe-rebench | candidate | 0.348 | 13.8 | 13.3 | 8437 | 25903 | 235487 | 35430 | 3246 | 593 |
| opus | swe-rebench | default | 0.364 | 13.5 | 13.6 | 8077 | 29273 | 262872 | 42381 | 3161 | 473 |
| opus | swe-rebench | codemode | 0.363 | 11.4 | 10.5 | 8574 | 29530 | 217871 | 42439 | 3561 | 349 |
| opus | shellbench | candidate | 0.275 | 9.7 | 9.9 | 5964 | 26109 | 127178 | 45385 | 1822 | 61 |
| opus | shellbench | default | 0.270 | 8.1 | 8.0 | 5541 | 27513 | 107761 | 50481 | 1796 | 54 |
| opus | shellbench | codemode | 0.269 | 6.7 | 5.7 | 5218 | 29024 | 96783 | 54087 | 1650 | 50 |
| sonnet | swe-rebench | candidate | 0.080 | 7.6 | 6.9 | 3623 | 14903 | 68757 | 17878 | 1293 | 218 |
| sonnet | swe-rebench | default | 0.075 | 7.2 | 6.7 | 3309 | 14239 | 65812 | 15908 | 1032 | 186 |
| sonnet | swe-rebench | codemode | 0.092 | 6.9 | 5.9 | 4105 | 17094 | 77477 | 20592 | 1451 | 194 |
| sonnet | shellbench | candidate | 0.088 | 6.7 | 6.4 | 3944 | 17220 | 57781 | 30364 | 767 | 31 |
| sonnet | shellbench | default | 0.088 | 5.9 | 5.4 | 3746 | 18190 | 51570 | 33669 | 797 | 30 |
| sonnet | shellbench | codemode | 0.087 | 5.5 | 4.5 | 3589 | 18210 | 53641 | 33057 | 727 | 30 |
| opus | automationbench | candidate | 0.145 | 10.1 | 9.2 | 3239 | 13092 | 75732 | 19396 | 1179 | 40 |
| opus | automationbench | default | 0.181 | 9.0 | 8.2 | 3432 | 18573 | 97036 | 29904 | 1271 | 37 |
| opus | automationbench | codemode | 0.180 | 9.2 | 8.2 | 3491 | 18155 | 97951 | 29181 | 1222 | 36 |
| sonnet | automationbench | candidate | 0.043 | 6.6 | 5.6 | 1860 | 8450 | 31238 | 12176 | 494 | 19 |
| sonnet | automationbench | default | 0.052 | 7.2 | 6.8 | 2029 | 10563 | 54724 | 17036 | 550 | 20 |
| sonnet | automationbench | codemode | 0.054 | 7.3 | 6.3 | 2118 | 10972 | 54685 | 17545 | 612 | 22 |

A rough cost attribution of the Shellmode arm (an earlier pass, regex labels, treat as a starting point):

- Opus SWE-rebench: file-writing call arguments 27%, thinking 19%, fixed first request ("prefix") 11%, search results 9%, test results 7%, read results 6%, final and interim text 5%, other call arguments 8%, per-turn overhead 3%.
- Opus ShellBench: file-writing arguments 21%, read results 19%, search and listing results 17%, thinking 13%, prefix 7%, text 6%.
- Sonnet SWE-rebench: file-writing arguments 24%, prefix 19%, thinking 13%, test results 10%, search results 8%.
- Total call-argument cost is about equal in all three arms.

## What an earlier, shallower pass concluded (verify or overturn; do not just repeat)

1. On coding tasks the tool layer can move cost only about 3-4%; about 5-10% is "avoidable" measured against each task's cheapest solved run; no single waste pattern exceeds 3%.
2. Restating old text in edits is 18% of edit characters, about 2.4% of SWE-rebench cost.
3. When the 10 KiB cap cuts a batched multi-file read, Opus re-reads the same file (21 of 24 cuts on Opus SWE-rebench); Sonnet never opens the saved log (0 of 37 cuts). Worth 1.5-3% of coding cost.
4. Batching: single-call turns are about equally common in every arm, so "batch more" has nothing to act on.
5. Flat `find` listings cost about 2.2% of ShellBench; hand-written pdf/xlsx/eml conversion 2-3% of ShellBench (called out of scope).
6. MCP tasks: write calls echo the whole record back (6% of cost, 2.5% capturable); every run opens with `--list` (2.0-2.6%); thin `--list` causes `--help` lookups and bad queries (2.4%); raw JSON printed where the compact view was 2% longer in characters but cheaper in tokens; repeated lines 1.6-2.1%.
7. No tool cause for Shellmode's lower solved count on Opus AutomationBench (hr-5058 needs a guessed spreadsheet id; sales-1116 fails a wording check in every arm).
8. A retracted claim: "Shellmode's test output is bigger" came from a regex that labelled ordinary `.java` reads as test runs. Regex labels in this data are unreliable. Check samples by eye before you trust a count.

The owner re-asked the question after reading that answer and added "focus on coding performance". So the bar for this round: either find larger levers on coding (including architectural ones), or prove with numbers why they cannot exist.

## Data

Everything is in `D:/Projects/epsilon/.audit/edge3/`.

- `edge3.db` (sqlite, 38 MB, read-only for you). Its per-run cost sums match the recorded costs.
  - `runs(id, exp, model, arm, task, source, rep, status, cost, turns, agent_sec, n_calls, trial_dir, session, system_chars, tools_chars, user_chars, c_input, c_output, c_read, c_write, c_warm, n_warm, t_input, t_output, t_read, t_write, result_chars, thinking_chars, text_chars)` — `model` is `opus` or `sonnet`; `status` is `solved` or `unsolved`; `c_*` are dollars, `t_*` tokens; `c_warm` is cache-warming calls Pi makes during long tool calls.
  - `system(run, seq, section, text)` — the first request's system prompt sections, `toolsAdded` (JSON of registered tools; registered is not the same as shown to the model) and `user` (the task prompt).
  - `turns(run, idx, ts, model_ms, input, output, cache_read, cache_write, cost, c_output, c_read, c_write, n_calls, stop, thinking, text, thinking_chars, text_chars, call_chars)` — one row per assistant message, with the thinking and text in full.
  - `calls(run, turn, idx, tool, cat, cmd, args_json, arg_chars, result, result_chars, is_error, exit_code, truncated, tool_ms, shellmode, discovery)` — one row per tool call with the full command and full result text. `cat` is a rough regex label (first match wins; wrong for codemode scripts and compound commands). `truncated` is a regex guess. Build your own classifier and check it on samples.
- `tl.py` — viewer: `python -I tl.py runs --task nanobot --model opus`, `python -I tl.py show <run id> [--cmd N --res N --think N] [--turn I]`, `python -I tl.py first <run id>`.
- `runs.trial_dir` holds each run's files: `verifier/report.json` and `verifier/test-stdout.txt` (SWE-rebench), `verifier/scorecard.json` with the judge's reasons (ShellBench), `verifier/assertion_results.json` (AutomationBench), `agent/pi.txt`.
- Shellmode's source: `C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/src/` (11 files, 1,629 lines) and `docs/`.
- Pi 1.8.0's source and docs: `C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/node_modules/@earendil-works/pi-coding-agent/`.
- `extract2.py` built the database, if you need to see how a column was derived.

## Rules

- Read-only on everything outside your work folder. Never change, create or delete files under `C:/Users/holybaechu/.t3/worktrees/` or `D:/Projects/epsilon/` except inside `D:/Projects/epsilon/.audit/edge3/work/<your key>/`. No git commands that change state. No Docker, no model API calls, no benchmark runs, no package installs.
- Save your scripts and outputs in `D:/Projects/epsilon/.audit/edge3/work/<your key>/` (create it with `mkdir -p`; write files with Bash heredocs). If writing is blocked, run scripts inline with `python -I - <<'EOF'`.
- Python is 3.15 with the standard library only (no numpy or pandas). `sqlite3` is available. Run Python with `-I`. This is Windows with Git Bash: inside scripts use `C:/...` and `D:/...` paths.
- Quantify everything: dollars per run and percent of the Shellmode arm's cost for that model and source, with the number of runs behind it. Say for each number whether it is measured, inferred or a guess.
- Report per model. Opus and Sonnet behave differently, and a claim has to hold on both to be a headline.
- A saving estimate must say what the model would do instead. Tokens removed in one place often come back elsewhere (a hidden result gets re-fetched, a shorter view costs an extra turn). Use the other arms as natural experiments where you can.
- "Solve equal or more" is a hard constraint. For each idea, say what it does to solved runs and what evidence you have.
- Do not use the confirm tasks' answers to tune an idea to these 28 tasks. Ideas have to be general.
- Your final answer is data for a synthesis step, not a message to a person. Be dense and exact.
