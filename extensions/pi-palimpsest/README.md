<h1 align="center">pi-palimpsest</h1>

<p align="center">Let the Pi agent cut its own context, so long sessions cost less. The session keeps every original.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-palimpsest"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-palimpsest"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.2.0 or later" src="https://img.shields.io/badge/pi-1.2.0%2B-6f42c1"></a>
</p>

<p align="center"><a href="#install">Install</a> · <a href="#results">Results</a> · <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/docs/how-it-works.md">How it works</a> · <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/CHANGELOG.md">Changelog</a></p>

Pi sends the whole conversation with every request. A 40 KB file the agent read once, an hour ago, is still paid for on every request after it. Palimpsest lets the agent remove the messages it no longer needs and shorten the ones it keeps. It edits a file of its own context with the tools it already has, and the next request carries the shorter context.

Nothing is lost. The edits are Pi `context_edit` entries, so the session file keeps every original message, and `/tree` to a point before an edit shows it again.

## Install

```bash
pi -e npm:@holybaechu/pi-palimpsest        # this session only
pi install npm:@holybaechu/pi-palimpsest   # every session
```

You need Pi 1.2.0 or later. There is nothing to configure.

After Pi has inspected a large log, try asking:

```text
Shorten the build log in your context to the failing test name and assertion.
Leave the log file on disk alone.
```

Pi shows a report when an edit takes effect. Use `/tree` to return to a point before the edit if the agent needs the original context again.

## Results

We ran two sets of 14 errands on Opus 5.5, three times each with and without Palimpsest. Each run used one Pi session. We paused for six minutes before requests 4, 7, 10 and 13 to let the prompt cache expire.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/holybaechu/pi-extensions/5c251d98a7a5c95e16589aef8c375a3c107a565c/extensions/pi-palimpsest/docs/prompt-size-dark.svg">
  <img src="https://raw.githubusercontent.com/holybaechu/pi-extensions/5c251d98a7a5c95e16589aef8c375a3c107a565c/extensions/pi-palimpsest/docs/prompt-size.svg" alt="Across 14 requests, stock Pi's prompt grew to 154,998 tokens. With Palimpsest it peaked at 54,737 tokens.">
</picture>

*First run of `side-projects` on Opus 5.5. Each point shows the largest prompt Pi sent while handling that user request. Shaded bands mark the pauses.*

Across both tasks and all three repetitions:

| | Stock Pi 1.10.0 | Palimpsest 0.2.0 |
|---|---|---|
| Cost of 6 runs | $24.66 | $13.35 |
| Median peak prompt | 142,496 tokens | 55,266 tokens |
| Runs that passed every step | 6 of 6 | 6 of 6 |

Median cost fell 50% on `side-projects` and 34% on `home-admin`. The geometric mean of the two cost ratios was 0.572 (43% lower). After each pause, Pi had to cache the prompt again, so a shorter prompt also meant fewer tokens to write. Two tasks are too few to establish statistical significance. The [report](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/bench/results/ab-errands-idle-opus-5-5/report.md) and its [pre-registration](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/bench/results/ab-errands-idle-opus-5-5/preregistration.md) have the details, and [the bench](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/bench/README.md) has every run.

## What the agent sees

After each turn that runs tools, the last tool result ends with a status line:

```
[palimpsest] context 48,213 / 200,000 tokens | file /tmp/pi-palimpsest/<id>/context.jsonl
Applied your edit: removed 14 messages and rewrote 2, about 12,300 tokens fewer.
```

When you send a new request and an edit would pay for itself, a note follows it:

```
[palimpsest] Your context file is /tmp/pi-palimpsest/<id>/context.jsonl. These are its largest messages from before this request:
- e01ddb87: bash result, about 17,250 tokens
- f19d2028: read result, about 11,000 tokens
Removing them saves about 28,250 tokens on every later request. The edit makes the next request write about 9,400 tokens to the cache again, which pays off after about 4 requests.
Before you start, remove from the file what this request does not need. Keep whatever it does need.
```

The agent decides what to cut. Each line of the file is one message. Deleting a line removes the message, and changing its `content` rewrites it. Palimpsest adds no tool and sets no context limit.

## How it works

- Before each request, Palimpsest writes the messages the agent can edit to `context.jsonl` in the temp directory.
- At the end of the turn, it diffs the file and applies the changes as `context_edit` entries. Removing a tool call removes its result, so providers never see an orphan.
- An edit makes the next request write the cache again from the edited message on. Palimpsest suggests an edit only when the tokens it saves over the next 30 requests outweigh that write, at the model's prices. On Anthropic's API, it adds a cache breakpoint before the edit so the request still reads the cache up to there.
- If the request after an edit fails with an error a retry cannot fix, Palimpsest undoes the edit.

[How it works](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/docs/how-it-works.md) covers the file format, what an edit can change and how the note decides.

## When it does not help

- **Short sessions.** The note comes with a new request, so in a session of one or two requests the agent rarely edits. On 24 short tasks, an earlier version cost about the same as stock Pi (9% less, p = 0.26) and the agent never edited.
- **One long task.** Within a single request the agent sees only the status line, and it seldom edits on that alone.
- **Edits that do not pay.** The agent can edit at any time, not only when the note suggests it. An edit far back in a large context makes the next request write most of it to the cache again.

Pi's compaction still runs when the context passes its threshold. Edits keep the context smaller, so it runs later or not at all.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/LICENSE)

## See also

- [Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442), Microsoft Research and others, 2026, and [the Freehand harness](https://github.com/microsoft/FreeHand). Freehand has the model edit its transcript as a file. Palimpsest brings that to Pi, with the originals kept in the session.
- [Contributing](https://github.com/holybaechu/pi-extensions/blob/main/CONTRIBUTING.md)
