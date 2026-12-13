# Token efficiency, 2026-12-11

Which Shellmode changes would cut tokens while solving as many tasks? The data is the confirm A/B/C (600 runs, `bench/results/confirm-*`) and the held-out A/B/C (432 runs, `bench/results/ab-heldout-*-codemode-default`).

## Answer

Coding has no large saving left in the tool layer. The certain changes add up to about 3% of coding cost on Opus and 5% on Sonnet, and replaying them on the held-out runs gives the same. MCP has about 13%. Nothing here is built.

| Change | Coding, Opus / Sonnet | Note |
|---|---|---|
| Drop `timeout` from the bash schema | about 1.5% / 1.5% | Pi's strict schemas put it on every call. Ship with the next row. |
| Keep the cache warm during calls over 5 minutes | 0 / 1.3% on SWE-rebench | Rests on a few misses in 2-3 tasks |
| Cache breakpoint before the task-specific system prompt | 0.1-0.7% / 0.2-1.7% | Pays only when another session ran within 5 minutes |
| Group `find` listings by directory in the printed view | ShellBench 1.3% / 1.2% | Lossless |
| `cmd && shellmode done` ends the run from its last call | 2-5%, unproven | Adoption guessed; risk of stopping early |
| MCP: short acknowledgement of write calls | AutomationBench 6.4% / 6.3% | Sized on one mock server |
| MCP: fixed bash description, no mid-session redeclaration | AutomationBench 2.1% / 3.0% | |

Ruled out: any cap-size change, a batch or merged-call form, an edit command, an exit-status line, a sticky working directory, a git-diff digest and a timeout floor.

Testing limits: a 24-task, 3-rep A/B meets the win rule for a true 5% saving 2% of the time on Opus and 9% on Sonnet. Changes designed here must not be judged on the confirm tasks or on the 8 held-out ShellBench tasks, which are also confirm tasks.

## Files

- `EVIDENCE.md`: where the cost goes and what has size. `HELDOUT.md`: the held-out check. `checklist.md`: the order of work.
- `results/`, `results2/`, `results3/`: each agent's report as JSON, from the three rounds (evidence, design, held-out check). `python digest.py` prints them.
- `work/`: the agents' scripts and outputs. Paths in them point at where this ran, `D:/Projects/epsilon/.audit/edge3`. Pickle caches are left out.
- `edge3.db`: the confirm runs, with every call's command, result, thinking and timing. Tables `runs`, `system`, `turns`, `calls`; costs include cache warming. `DATA.md` describes the columns.
- `heldout.db`: the held-out codemode/default runs, Shellmode c55632d on Pi 1.7.0, in the same tables. Its costs leave out cache warming.
- `python tl.py runs --task <task> --model opus` browses runs; set `EDGE_DB=heldout.db` for the held-out runs.
- `python extract2.py <bench dir> <out.db> <runs.jsonl ...>` rebuilds a database from the run transcripts, which stay out of git.
