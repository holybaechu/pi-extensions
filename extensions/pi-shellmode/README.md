<h1 align="center">pi-shellmode</h1>

<p align="center">Call Pi tools from bash or PowerShell. Pipe the results into the next command.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-shellmode"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-shellmode"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.10.0 or later" src="https://img.shields.io/badge/pi-1.10.0%2B-6f42c1"></a>
</p>

To find install commands on a web page, the agent can pipe an MCP response into `grep` instead of sending the whole page to the model:

```sh
shellmode fetch fetch --url https://deno.com | grep -i install
```

The first `fetch` names the MCP server. The second names its tool. Pi runs the usual hooks and permission checks. The model sees only the matching lines.

## Try it

Start Pi with Shellmode for one session:

```sh
pi -e npm:@holybaechu/pi-shellmode
```

Ask Pi to run `shellmode --list`. Each MCP server appears as a group. Tools without a namespace appear under `tools`. The `shellmode` command works only inside Pi's shell calls.

To use Shellmode in future sessions, run this in your terminal:

```sh
pi install npm:@holybaechu/pi-shellmode
```

By default, the agent reads and edits text files in the shell. To keep Pi's `edit` and `write` tools, add this to `~/.pi/agent/settings.json` and run `/reload`:

```json
{
	"shellmode": {
		"declare": ["edit", "write"]
	}
}
```

[Command reference](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/command.md) · [Configuration and SDK](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/configuration.md) · [Windows](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/windows.md) · [How it works](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/how-it-works.md)

## Benchmark

On [AutomationBench](https://github.com/zapier/AutomationBench), Shellmode and Pi's default tools each solved 39 of 120 runs on Opus 5.5. Shellmode cost $0.41 per solve, compared with $0.50 for Pi's defaults. On Sonnet 5.5, Shellmode cost less per solve but solved five fewer runs.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/holybaechu/pi-extensions/d9f9a385f909852bf723237ab3bc55faa885df42/extensions/pi-shellmode/docs/assets/cost-per-solve-dark.svg">
  <img src="https://raw.githubusercontent.com/holybaechu/pi-extensions/d9f9a385f909852bf723237ab3bc55faa885df42/extensions/pi-shellmode/docs/assets/cost-per-solve.svg" alt="Cost per solve and successful runs for five setups. Shellmode had the lowest cost per solve on Sonnet. On Opus, Freehand and Shellmode both cost about $0.41 per solve, but Freehand solved 10 more runs.">
</picture>

Each setup ran 40 tasks three times per model. The bars include the cost of failed attempts. On Opus, [Freehand](https://github.com/microsoft/FreeHand) solved 49 runs to Shellmode's 39. The difference was statistically significant.

<details>
<summary>Exact costs and solve counts</summary>

| Setup | Sonnet solves | Sonnet cost per solve | Opus solves | Opus cost per solve |
|---|---:|---:|---:|---:|
| Shellmode | 32 | $0.1668 | 39 | $0.4112 |
| Pi defaults | 37 | $0.1988 | 39 | $0.4982 |
| Codemode | 28 | $0.2591 | 45 | $0.4241 |
| Direct MCP tools | 36 | $0.3065 | 41 | $0.7634 |
| Freehand | 33 | $0.2145 | 49 | $0.4080 |

</details>

The [Sonnet report](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/results/ab-fresh-sonnet-5-5-all/report.md) and [Opus report](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/results/ab-fresh-opus-5-5-all/report.md) also compare median cost per task. By that measure, Shellmode cost 25% less than Pi's defaults on Sonnet and 19% less on Opus. The reports use the geometric mean of the per-task cost ratios.

On [20 coding and shell tasks](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/README.md#results), neither model showed a statistically significant overall cost difference between Shellmode and Pi defaults, Codemode, or Freehand. [Issue #22](https://github.com/holybaechu/pi-extensions/issues/22) tracks the Freehand comparisons.

Two [later runs](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/README.md#results) of Shellmode 1.0.0 against Freehand, each on 40 new AutomationBench tasks, repeated the AutomationBench result. Shellmode cost 24-30% less per task. On Opus, Freehand solved more runs, 73 to 64 and 63 to 59; only the first gap was statistically significant. On Sonnet, Shellmode solved 46 runs to 39, then 49 to 50. On the same 20 coding and shell tasks, Shellmode cost 11-18% more per task than Freehand in both runs on both models. Those runs were preregistered to test changes to Shellmode, not to compare 1.0.0 with Freehand.

The results above are for Shellmode 1.0.0. Version 2.0.0 shortens Shellmode's own text. On [40 more new AutomationBench tasks](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/README.md#results), run five times each, it cost 5% less than 1.0.0 on Opus 5.5 and 7% less on Sonnet 5.5, with no significant difference in solves. That is below the 10% we set in advance for calling it a win. It cost 28-33% less than Freehand there. On the 20 coding and shell tasks, it cost about the same as 1.0.0 and about 10% more than Freehand.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/LICENSE)
