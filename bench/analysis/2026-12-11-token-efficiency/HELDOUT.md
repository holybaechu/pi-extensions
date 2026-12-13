# Held-out data (pass 3)

Read `DATA.md` and `EVIDENCE.md` first. This file adds a second data set and the question it raises.

## The data

`D:/Projects/epsilon/.audit/edge3/heldout.db` has the same tables as `edge3.db` (see DATA.md). It holds the two experiments `ab-heldout-opus-5-5-codemode-default` and `ab-heldout-sonnet-5-5-codemode-default`: 432 runs, 24 held-out tasks x 3 reps x 3 arms x 2 models. Per-run cost sums match the recorded costs.

- Tasks: 8 SWE-rebench (arcadedb-4455, codex-lb-744, floci-1021, kestra-16119, typescript-go-4194, base-ui-4903, oxc-22623, restish-337), 8 ShellBench, 8 AutomationBench. The 8 SWE-rebench and 8 AutomationBench tasks are not in the confirm set. All 8 held-out ShellBench tasks (127933, 39f287, 446234, 507c59, 78111f, 7a1d9e, b6e11d, e75ffc) are also among the 12 confirm ShellBench tasks (checked against both `runs.jsonl` files; the confirm rule took "every candidate, with no draw"). So for ShellBench the held-out split is not independent of the confirm transcripts.
- Arms: `candidate` = Shellmode at commit c55632d (2026-12-08) on Pi 1.7.0; `default` and `codemode` = stock Pi 1.7.0. The confirm data in `edge3.db` is Shellmode at 991f1b0 on Pi 1.8.0.
- What differs in the Shellmode arm since c55632d, on a coding task: at c55632d the bash description still carried Pi's sentence "Output is truncated to last 2000 lines or 50KB", although Shellmode already cut output at 10 KiB / 256 lines. Commits 969270e, c22482d and 887a0e0 replaced it with the true limit ("Output over 256 lines or 10KB keeps only its start and end ..."). Everything else changed since then concerns MCP results. `git -C D:/Projects/epsilon log --oneline c55632d..991f1b0 -- src` lists the commits (read-only; do not change the repository).
- Viewer: `EDGE_DB=D:/Projects/epsilon/.audit/edge3/heldout.db python -I D:/Projects/epsilon/.audit/edge3/tl.py runs --task typescript-go --model opus` (and `show <run id>`, `first <run id>` as in DATA.md). Without `EDGE_DB` the viewer reads `edge3.db`. Run ids in the two databases are unrelated.
- Each run's files are under `runs.trial_dir` (verifier reports, `agent/pi.txt`).
- Other held-out experiments exist only as cost tables: `C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench/results/ab-heldout-*/runs.jsonl` and `aa-heldout-sonnet-5-5-20261206/runs.jsonl`. Seven of them ran a Shellmode arm (various commits before 991f1b0, all Pi 1.7.0) on the same 8 held-out SWE-rebench tasks. `bench/stats.py` and `bench/report.py` in that worktree hold the benchmark's statistic.

## What the held-out data shows

Mean cost per run in `heldout.db`:

| model | source | Shellmode | default | codemode | turns (S / d / c) |
|---|---|---|---|---|---|
| opus | SWE-rebench | $0.4245 | $0.3883 | $0.3426 | 18.6 / 17.3 / 13.2 |
| opus | ShellBench | $0.2777 | $0.2824 | $0.2614 | 9.9 / 8.4 / 7.0 |
| sonnet | SWE-rebench | $0.1171 | $0.1076 | $0.1043 | 10.8 / 9.5 / 9.1 |
| sonnet | ShellBench | $0.0958 | $0.0945 | $0.0948 | 7.0 / 6.0 / 5.6 |

Held-out SWE-rebench, median cost per task. The Shellmode column is the median over the 7 experiments that ran a Shellmode arm; default and codemode come from one experiment.

| task | Opus Shellmode (min-med-max) | Opus codemode | Opus default | Sonnet Shellmode | Sonnet codemode | Sonnet default |
|---|---|---|---|---|---|---|
| arcadedb-4455 | 0.859-0.981-1.098 | 0.884 | 1.051 | 0.353 | 0.346 | 0.433 |
| codex-lb-744 | 0.229-0.262-0.464 | 0.220 | 0.267 | 0.042 | 0.034 | 0.041 |
| floci-1021 | 0.271-0.309-0.353 | 0.274 | 0.345 | 0.072 | 0.056 | 0.076 |
| kestra-16119 | 0.152-0.167-0.181 | 0.172 | 0.167 | 0.043 | 0.045 | 0.049 |
| typescript-go-4194 | 0.153-0.245-0.285 | 0.142 | 0.156 | 0.114 | 0.074 | 0.067 |
| base-ui-4903 | 0.416-0.509-0.551 | 0.480 | 0.590 | 0.049 | 0.109 | 0.064 |
| oxc-22623 | 0.339-0.377-0.437 | 0.366 | 0.408 | 0.077 | 0.087 | 0.084 |
| restish-337 | 0.155-0.190-0.224 | 0.171 | 0.175 | 0.037 | 0.039 | 0.037 |

Geometric mean of (Shellmode median over 7 experiments / other arm): Opus 1.148 against codemode (dearer on 7 of 8 tasks) and 1.014 against default; Sonnet 0.990 and 0.979. On the confirm tasks the same ratios are Opus 0.992 and 1.005, Sonnet 0.976 and 1.070.

## The questions

1. On Opus, codemode is about 13% cheaper than Shellmode on the held-out SWE-rebench tasks and about equal on the confirm ones. Is that a real advantage of codemode's interface, and if so what is the mechanism and can the shell tool get it?
2. typescript-go-4194 costs the Shellmode arm 55-70% more than both stock arms, on both models, across 7 experiments. Why?
3. Do the round-2 measurements in EVIDENCE.md (made on the confirm runs) hold on these runs?
