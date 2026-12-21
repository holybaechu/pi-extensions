<h1 align="center">pi-shellmode</h1>

<p align="center">Call Pi tools from bash or PowerShell. Pipe the results into the next command.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-shellmode"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-shellmode"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.10.0 or later" src="https://img.shields.io/badge/pi-1.10.0%2B-6f42c1"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/holybaechu/pi-extensions/main/extensions/pi-shellmode/docs/assets/hero-dark.svg">
  <img src="https://raw.githubusercontent.com/holybaechu/pi-extensions/main/extensions/pi-shellmode/docs/assets/hero-light.svg" alt="A bash loop that calls an MCP fetch tool">
</picture>

One bash call fetches three homepages through an MCP server and filters them with `grep`. The model sees the install lines instead of three full pages. Pi still checks permissions and runs hooks for each tool call.

## Try it

```sh
pi -e npm:@holybaechu/pi-shellmode       # this session only
pi install npm:@holybaechu/pi-shellmode  # future sessions
```

Ask Pi to **run `shellmode --list` and show the available groups**. The command exists only inside Pi's shell calls, not in your terminal. Your extensions appear under `tools`; each MCP server has its own group.

With an MCP server named `fetch` that provides a `fetch` tool, ask Pi to run:

```sh
shellmode fetch fetch --url https://deno.com | grep -i install
```

By default, the model uses the shell to read and edit text files. To keep Pi's `edit` and `write` tools alongside the shell, set `"shellmode": { "declare": ["edit", "write"] }` in `settings.json` and run `/reload`. On Windows, use Git Bash or start Pi with `pi --tools +powershell,-bash`.

[Command reference](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/command.md) · [Configuration and SDK](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/configuration.md) · [Windows](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/windows.md) · [How it works](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/how-it-works.md)

## Benchmark

Shellmode cost less on [AutomationBench](https://github.com/zapier/AutomationBench), where agents use business apps over MCP. On the 20 SWE-rebench and ShellBench tasks, we found no statistically significant overall cost difference against Pi's defaults, Codemode or Freehand.

Each model ran 40 AutomationBench tasks three times per setup. **Cost ratio** compares Shellmode to the named setup, so 0.75 means Shellmode cost 25% less. **Solved** counts successful runs out of 120.

| Setup | Sonnet 5.5: Shellmode / setup | Sonnet solved | Opus 5.5: Shellmode / setup | Opus solved |
|---|---:|---:|---:|---:|
| Shellmode | 1.00 | 32 | 1.00 | 39 |
| Pi defaults | 0.75 | 37 | 0.81 | 39 |
| Codemode | 0.76 | 28 | 0.81 | 45 |
| Direct MCP tools | 0.52 | 36 | 0.52 | 41 |
| [Freehand](https://github.com/microsoft/FreeHand) | 0.76 | 33 | 0.78 | 49 |

**Freehand solved 10 more runs on Opus**, a statistically significant gap. Shellmode failed the solve check in that comparison. [Issue #22](https://github.com/holybaechu/pi-extensions/issues/22) tracks the trade-off.

The ratio is the geometric mean of per-task median cost ratios. See the [Sonnet](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/results/ab-fresh-sonnet-5-5-all/report.md) and [Opus](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/results/ab-fresh-opus-5-5-all/report.md) reports for the statistical tests, or the [benchmark guide](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/README.md#results) for the other workloads.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/LICENSE)
