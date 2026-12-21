<h1 align="center">pi-shellmode</h1>

<p align="center">Call Pi tools from bash or PowerShell. Pipe the results into the next command.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-shellmode"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-shellmode"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.10.0 or later" src="https://img.shields.io/badge/pi-1.10.0%2B-6f42c1"></a>
</p>

Shellmode lets the agent filter tool output before the model sees it. For example, with an MCP server named `fetch`, Pi can find install instructions in one shell call:

```sh
shellmode fetch fetch --url https://deno.com | grep -i install
```

The first `fetch` names the server. The second names its tool. Pi runs its usual hooks and permission checks. Only the matching lines reach the model.

## Try it

Start Pi with Shellmode for one session:

```sh
pi -e npm:@holybaechu/pi-shellmode
```

Ask Pi to run `shellmode --list`. The command works inside Pi's shell calls, not in your terminal. The list shows a group for each MCP server. Tools without a namespace appear under `tools`.

To keep Shellmode for future sessions, run this in your terminal:

```sh
pi install npm:@holybaechu/pi-shellmode
```

By default, the agent reads and edits text files in the shell. To keep Pi's `edit` and `write` tools, add `"shellmode": { "declare": ["edit", "write"] }` to `settings.json` and run `/reload`.

[Command reference](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/command.md) · [Configuration and SDK](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/configuration.md) · [Windows](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/windows.md) · [How it works](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/how-it-works.md)

## Benchmark

On [AutomationBench](https://github.com/zapier/AutomationBench), Shellmode cost 25% less than Pi's default tools on Sonnet 5.5 and 19% less on Opus 5.5. Each setup ran 40 tasks three times. We compared median costs per task.

On Opus, [Freehand](https://github.com/microsoft/FreeHand) solved 49 runs to Shellmode's 39. The difference in solves was statistically significant. Both cost about $0.41 per solve.

| Setup | Sonnet solves | Sonnet cost per solve | Opus solves | Opus cost per solve |
|---|---:|---:|---:|---:|
| Shellmode | 32 | $0.167 | 39 | $0.411 |
| Pi defaults | 37 | $0.199 | 39 | $0.498 |
| Codemode | 28 | $0.259 | 45 | $0.424 |
| Direct MCP tools | 36 | $0.307 | 41 | $0.763 |
| Freehand | 33 | $0.215 | 49 | $0.408 |

Cost per solve is the total cost of all 120 runs divided by the number of successful runs. The [Sonnet report](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/results/ab-fresh-sonnet-5-5-all/report.md) and [Opus report](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/results/ab-fresh-opus-5-5-all/report.md) use the geometric mean of per-task cost ratios for the primary comparison.

On [20 coding and shell tasks](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/README.md#results), neither model showed a statistically significant overall cost difference between Shellmode and Pi defaults, Codemode, or Freehand. [Issue #22](https://github.com/holybaechu/pi-extensions/issues/22) tracks the Freehand comparisons.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/LICENSE)
