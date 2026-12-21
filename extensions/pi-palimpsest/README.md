<h1 align="center">pi-palimpsest</h1>

<p align="center">Trim the model's context without deleting Pi's session history.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-palimpsest"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-palimpsest"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.2.0 or later" src="https://img.shields.io/badge/pi-1.2.0%2B-6f42c1"></a>
</p>

<p align="center"><a href="#install">Install</a> · <a href="#results">Results</a> · <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/docs/how-it-works.md">How it works</a> · <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/CHANGELOG.md">Changelog</a></p>

A build log can stay in the model's context long after you fix the failing test. You still pay for those tokens on later requests. Palimpsest lets the agent keep the failing assertion and drop the rest of the log. Pi keeps the original in the session.

## Install

Try Palimpsest for one session:

```sh
pi -e npm:@holybaechu/pi-palimpsest
```

After Pi has inspected a large log, try asking:

```text
Shorten the build log in your context to the failing test name and assertion.
Leave the log file on disk alone.
```

Pi shows a report when an edit takes effect. Use `/tree` to return to a point before the edit if the agent needs the original context again.

To use Palimpsest in future sessions, run `pi install npm:@holybaechu/pi-palimpsest` in your terminal. No configuration is required.

## Results

We ran two sets of 14 errands on Opus 5.5, three times each with and without Palimpsest. Each run used one Pi session. We paused for six minutes before requests 4, 7, 10 and 13 to let the prompt cache expire.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/holybaechu/pi-extensions/5c251d98a7a5c95e16589aef8c375a3c107a565c/extensions/pi-palimpsest/docs/prompt-size-dark.svg">
  <img src="https://raw.githubusercontent.com/holybaechu/pi-extensions/5c251d98a7a5c95e16589aef8c375a3c107a565c/extensions/pi-palimpsest/docs/prompt-size.svg" alt="Across 14 requests, stock Pi's prompt grew to 154,998 tokens. With Palimpsest it peaked at 54,737 tokens.">
</picture>

*First run of `side-projects` on Opus 5.5. Each point shows the largest prompt Pi sent while handling that user request. Shaded bands mark the pauses.*

The table combines all six runs for each setup.

| Measure | Stock Pi 1.10.0 | Palimpsest 0.2.0 |
|---|---:|---:|
| Cost of 6 runs | $24.66 | $13.35 |
| Median peak prompt | 142,496 tokens | 55,266 tokens |
| Runs that passed every step | 6 of 6 | 6 of 6 |

Median cost fell 50% on `side-projects` and 34% on `home-admin`. After each pause, Pi had to cache the prompt again. A shorter prompt meant fewer tokens to write. Two tasks are too few to establish statistical significance.

[Experiment report](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/bench/results/ab-errands-idle-opus-5-5/report.md) · [Preregistration](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/bench/results/ab-errands-idle-opus-5-5/preregistration.md) · [All experiments](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/bench/README.md#results)

## When it does not help

The agent rarely trims context during a single request, even a long one. In [one test of 24 short tasks](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/bench/results/ab-heldout-sonnet-5-5-guard-2/report.md), the agent made no edits. The 9% drop in cost was not statistically significant.

Editing an early message can force Pi to rewrite much of the prompt cache. Palimpsest suggests an edit only if it expects the next 30 requests to save more than the rewrite costs. The agent decides what to cut. It can also edit without a suggestion.

## How it works

Before each request, Palimpsest writes the editable messages to a temporary `context.jsonl` file. The agent uses its existing tools to shorten or remove messages. At the end of the turn, Palimpsest records the changes as Pi `context_edit` entries. The next request uses the shorter context. Pi still compacts the conversation if it reaches the usual threshold.

See [the file format and edit rules](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/docs/how-it-works.md#the-context-file), [example status messages](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/docs/how-it-works.md#the-status-line), and [automatic undo](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/docs/how-it-works.md#undo-when-a-request-fails).

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-palimpsest/LICENSE)

## See also

- [Freehand: The Bitter Lesson Comes to Agent Harnesses](https://arxiv.org/abs/2612.02442), Microsoft Research and others, 2026, and [the Freehand harness](https://github.com/microsoft/FreeHand). Palimpsest borrows the idea of editing the transcript as a file from Freehand.
- [Contributing](https://github.com/holybaechu/pi-extensions/blob/main/CONTRIBUTING.md)
