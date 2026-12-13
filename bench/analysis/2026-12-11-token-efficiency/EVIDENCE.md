# Evidence from round 2, pass 1 (edge3)

Read `DATA.md` first. This file holds what 43 agents found and what their skeptics kept. Every number is for the Shellmode arm (`candidate`), E1, as percent of that arm's cost for the model and source, unless it says otherwise. "SWE" = SWE-rebench, "SB" = ShellBench, "AB" = AutomationBench.

Full results: `results/*.json`. Print them with `python -I digest.py sum|full|verdicts <key>` (keys: edits reads exec turns output solves fixed docs mcp-waste mcp-solves), `python -I digest.py task <task prefix>`, `python -I digest.py ctx surface|research-interfaces|research-reduction`. Set `N=1500` in the environment for longer clips. The agents' scripts are in `work/<key>/` and `work/refute-<key>/`.

## 1. Where the money goes

Cost split: output 43-48%, cache writes 37-49%, cache reads 6.5-13.5%.

- Output: call arguments about 25%, thinking 9.5% (Opus) / 6.6% (Sonnet), a fixed frame of about 65 tokens per call 4.9% / 5.1%, the final message 5.4% / 7.2%.
- A tool result's cost is 73-88% its first cache write. Later cache reads of all results are only 7.4% (Opus SWE), 7.2% (Opus SB), 4.1% (Sonnet SWE), 5.0% (Sonnet SB).
- Results (write plus reads): 27-29% of SWE cost, 41-44% of SB cost.
- The cache is intact: 0 misses in 2,651 Opus turns; 8 Sonnet misses, all from tool calls longer than 5 minutes.
- Measured chars per token: results 2.6 on SWE, 2.25 on SB, 2.0-2.05 on AB.
- One turn is worth $0.0047-0.0055 on Opus (1.5-1.7% of a run) and $0.0019 on Sonnet, before its own content.
- Within-arm spread is larger than the gap between arms on most tasks (e.g. Opus candidate $0.296-0.517 on one SB task).
- Cost per solved coding run already favours Shellmode: Opus $0.397 vs default $0.410 vs codemode $0.449; Sonnet $0.131 vs $0.142 vs $0.152.

## 2. Ruled out on coding (skeptics agree)

Each of these is under about 1.5% net, or a net loss.

- Edit syntax. 0 failed edits in 197 calls. 62-90% of edit characters are new content. Line- or hash-addressed edits: net 0.5-1.2%, with drift risk. An edit that prints a diff loses money (Pi's own edit returns one line; default shows the same rate of follow-up diffs). One first-class edit command: 0.1-0.9%; with Pi's edit tool offered, the models still prefer python heredocs (Opus 19 of 74 edits use it, Sonnet 2 of 43).
- Read and search shaping. Dedup of shown lines 0.4-0.8%; cut at file boundaries up to 0.6% on SWE; grep with auto-context and line-number gutters are net losses; outline-first views unproven. 43-46% of SWE view characters are never near later use (about 9% of cost), but only the model knows beforehand.
- Test and build digests. Build and test results are only 2.0-2.2% of cost; the digest ceiling is 0.6-0.75%. Auto-test after an edit: at most 0.
- Turn merging. No lever above about 2.5% net. Codemode takes 2.4-3.0 fewer turns at the same cost: its output saving (5.4% of Opus SB) is paid back on input.
- Mid-run pruning or masking of old results: pays only if (removed tokens x later turns) > 24 x (suffix tokens). Oracle 1.8% on Opus SWE, under 0.1% on Sonnet; fixed policies lose.
- Call overhead. `cd` prefixes 0.78% / 0.99% (314 of 320 Opus SWE calls start with `cd`; each call is a new shell). `"timeout": null` on every call 0.5-0.65% (Pi's strict schemas make optional fields required and nullable). Boilerplate about 1%. In-scope sum 1.5-2.5%.
- Published work agrees: on repository coding with Claude models, output compressors give -3% to +7% in billed cost; one code tool vs the default tool set is a tie; LSP tools cost more; no edit format, viewer or cap shows 5% or more.

## 3. What is left with size

### 3a. The tool-free final turn (largest)

Every run ends with a turn that calls no tool and writes a summary. Its share of cost: Opus SWE 8.8% (output 5.4, cache write 2.0), Opus SB 14.0% (7.3, 5.0), Sonnet SWE 14.7% (6.9, 6.2), Sonnet SB 16.2% (8.5, 5.9). All three arms are within about 1 point of each other.

- The non-output part (the cache write of the previous turn's output and result, plus the cache read of the whole context) is a gross upper bound of 3.4% / 6.7% / 7.8% / 7.7%.
- Pi lets a tool end the run: `execute()` may return `terminate: true`, which skips the follow-up model request when every result in that batch is terminating (`docs/extensions.md` line 2306, example `examples/extensions/structured-output.ts`). A `tool_call` handler can also return `{ block: true, terminate: true }`.
- The final message itself: the shortest seen is 1,685 chars (Opus) and 1,100 (Sonnet), despite Pi's "Be concise" rule. On SB it restates the deliverable in 12 of 12 tasks (6-13% of a run). The SB judge reads only the output files; SWE is graded by tests.
- Not yet sized: how often the last tool turn is one whose result the model must see (a test run) and how often it is a plain file write; what the saving is in a real session where a user message follows.

### 3b. The model's own written file bodies carried in context

After a call writes a file (heredoc, python script), its arguments are written to the cache on the next request and read on every later one. Carry cost of those arguments: Opus SWE 4.2% (5.9% counting every argument over 300 chars), Opus SB 3.2-3.9%, Sonnet SWE 2.8-4.7%, Sonnet SB 3.8-4.3%.

- Idea: replace the body with a stub (`[wrote N lines to F]`) in every request from the first one that carries it, so the cached prefix never changes. Shellmode already uses `context_with_system`.
- Skeptic: on SWE, 7 of 72 Opus edits anchor on text the model wrote 1-2 turns earlier, so net is about 2% there. On SB there are 0 dependent edits, but most deliverable heredocs come in the last two turns, so this overlaps 3a almost fully.
- Unverified: whether the API accepts a changed `tool_use` input beside signed thinking; whether the model starts writing stubs itself (imitation).

### 3c. The output cap cuts both ways

10 KiB / 256 lines, head plus tail, full output saved to a file.

- It saves where it stops whole-file reads and log dumps: harbor about 11% of Opus candidate; langchain4j 5-9%; eastvale Sonnet 27-37% cheaper than the baselines; helidon and nanobot (uncapped test-report and lint dumps of 24-51 KB in the other arms).
- It costs where the content was needed: b6e11d +19% (Opus) and +10% (Sonnet) against default, from 3-6 cuts per run and 4-6 extra turns; 79115d 4-8%; bb5136 5.7%; helidon about 5% (single-file source views cut, then overlapping re-reads); e75ffc 3-5%.
- Cut events: Opus SWE 24 of 320 calls, Opus SB 49 of 355, Sonnet SWE 6 of 165, Sonnet SB 37 of 231. After a cut, Opus re-reads (21 of 24 on SWE; about half overlap the cut range); Sonnet opens the saved log 0 of 43 times.
- Defects found: (i) a single long line (about 9 KB of HTML) is dropped whole by the line-based cut, so one file's header lands on the next file's content (127933, cost 4.5% of Opus there); (ii) one global middle cut through a batched multi-file read hides whole files without naming them (run 284 unsolved, Sonnet); (iii) raw PDF and zip bytes are printed and fill the kept tail (about 5% on 3b2664); (iv) the 256-line limit cuts outputs that are under 10 KiB.
- Possible solve risk: Opus hugegraph candidate 0/3 with 2-3 cuts per run. But 6 of that task's 8 unsolved runs are verifier false negatives (`cp TEST-*.xml` fails when several report files exist), so the count proves little.
- Earlier A/B in this repository: PR #14 ("output-cap fixes", showing more) failed the solved gate on Opus on the held-out split and was dropped. Read `bench/results/` in the Shellmode worktree for what exactly it changed before proposing a cap change.
- The bash description states the limit ("Output over 256 lines or 10KB keeps only its start and end..."). Models cut in advance: `find ... | head -100` appears in 216 of 216 SB runs (all arms, so partly habit). Self-cut listings hid needed directories in Sonnet candidate runs 277, 446, 302, 471 (unsolved) and default 278, 303, 469, Opus default 217.

### 3d. Listings and repeated lines (ShellBench mostly)

- Flat `find` listings: 2-12% of a SB run (507c59 Opus 16-19% with the model's own two-page split; a2439e Sonnet 17%). Grouping by directory removes about 29-37% of listing characters; collapsing numbered series more. Skeptic's net: about 2.2-2.4% of SB.
- Exact repeated lines of 20+ chars already shown in the run: 6.9% of result chars on Opus SWE (default 2.8%), 5.3% Sonnet SWE, 3.6% SB. Upper bound 1.4-1.8% of cost. On SB tasks with templated filler, folding near-duplicates is 2-6.5% per task (these corpora are synthetic; generality unknown).
- About 75% of dumped SB file content is from files never named again (22.9% of Opus cost, 18.8% Sonnet). Default is the same or higher, and the tasks plant decoys that must be read to reject. No arm shows a cheaper strategy that keeps its solves.

### 3e. Long calls

- Sonnet: 3 cache misses in candidate SWE runs come from builds longer than the 5-minute cache life. Pi warms the cache only when the estimated miss costs $0.05 or more, which never happens on Sonnet. 27-29% of Sonnet candidate cost on kueue; 1.5-1.7% of Sonnet SWE. A `cache_warming_decision` handler exists in Pi's extension types. Opus: warming already works (0.83% spent).
- A pipeline's exit code is its last stage's: `mvn -q ... | grep` or `| tail` that prints nothing was read as failure (hugegraph Sonnet 4-7%; langchain4j Opus 1.8%; helidon Opus 2.6% for silent success).
- Re-running a build with a different output filter: at most 0.7% Opus / 1.7% Sonnet.
- Shellmode is slower in wall-clock on 7 of 8 Opus SWE tasks (median 581 s vs 421 default vs 338 codemode). Time, not money, except through warming.

### 3f. Smaller coding items

- Final full `git diff` restating the model's own edits: tiptap 4.3% of Opus; Shellmode Opus pays 0.7 points more than default for diff output on SWE.
- Unguarded python `str.replace` in 17 of 35 Sonnet and 10 of 38 Opus edit scripts; one silent no-op found (tiptap 174).
- `strings`, `pdftotext` missing or hand-written converters on SB: 2-4% (gray).
- Shellmode's first request is already the smallest: about 1,035 tokens under default, 1,620 under codemode (worth 2.3-2.6% on Opus, about 5% on Sonnet). On a coding task the only Shellmode text in the request is the cap sentence in the bash description. Any new `shellmode` subcommand on coding tasks makes the Shellmode section appear (about 300 tokens, 0.7% Opus / 1.3% Sonnet).
- On SWE the whole system prompt is written fresh every run; only the tool block is read from cache across runs.

### 3g. MCP (AutomationBench)

- Write calls echo the record back: 6.3-8.0% of cost. Dropping echoed fields but keeping ids: about 3.5-3.9%; an id-only acknowledgement: 6.7-7.2%.
- Lazy MCP connect makes Pi declare bash again mid-session (a `tool_addition` of about 500 tokens) in 96 of 96 Shellmode MCP runs: 2.4% / 3.5% gross, about 2-3% net.
- Putting the tool list in the first prompt loses (-2.5% Opus, -5% Sonnet) because it breaks a 1,374-token prefix cached across runs, unless it sits after the cache breakpoint.
- List compaction 1-1.7%; envelope rule 1-1.5%; repeated lines 2.5% / 1.9%.
- No unsolved run has a tool-layer cause. `get_many_rows` returns `success: true, rows: []` for an unknown spreadsheet; hr-5058 depends on guessing an id prefix.

## 4. Pi facts an extension can use (from the code reader)

- `prepareLoadout` (descriptions, hidden declarations); `tool_call` hook (mutable input, `block`, `terminate`); `tool_result` hook; an `execute` override (Shellmode already overrides bash and has the command in hand before it caps the output); `ctx.executeTool`; closure state per session; `context` and `context_with_system`; `turn_end` with `context_edit` entries; `before_provider_request`; `cache_warming_decision`.
- Every bash call is a new `bash -c` process: no working directory or environment persists.
- Shellmode's bridge lets a shell command run code inside the extension while its bash call runs (`shellmode <group> <tool>`). A new verb can be hard-coded in `parseCommand` or registered as a tool with exposure `codemode`.
- A tool description that changes mid-session becomes a tool delta in the transcript. Keep descriptions fixed from the first request.
- Changing bytes at position p in the context re-writes everything after p (25 times the read price).

## 5. Limits of this data

- The confirm tasks are now used up for any change designed from their transcripts: such a change must be tested on the held-out split or a fresh draw.
- Replays cannot show what the model would do with a different interface. Every saving that needs the model to behave differently is an estimate until an A/B runs.
- The benchmark is one prompt per run. A real session continues after the final message, which changes the value of anything that acts on the last turn.
