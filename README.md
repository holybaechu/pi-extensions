<h1 align="center">pi-shellmode</h1>

<p align="center">Call Pi tools from the shell. Pipe them, loop them, run them in parallel.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/pi-shellmode"><img alt="npm version" src="https://img.shields.io/npm/v/pi-shellmode"></a>
  <a href="https://github.com/holybaechu/pi-shellmode/blob/main/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.7.0 or later" src="https://img.shields.io/badge/pi-1.7.0%2B-6f42c1"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
  <img src="docs/assets/hero-light.svg" alt="A bash loop that calls an MCP fetch tool">
</picture>

The model gets one tool, its shell, and edits files with it. Your extensions' tools and MCP servers become `shellmode` commands inside it. Above, one bash call loops over three homepages, fetches each with the `fetch` server, and greps out the install lines. Each call still goes through Pi's hooks and permission checks.

## Try it

```bash
pi -e npm:pi-shellmode        # this session only
pi install npm:pi-shellmode   # every session
```

You need Pi 1.7.0 or later. On Windows, Pi's `bash` is Git Bash. To use PowerShell instead, run `pi --tools +powershell,-bash`.

## Cost

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/cost-dark.svg">
  <img src="docs/assets/cost-light.svg" alt="Shellmode's cost divided by stock Pi's, per model and benchmark">
</picture>

Over all 28 tasks, there is no measurable difference in cost between Shellmode and stock Pi, against Pi's default or its codemode, on Opus 5.5 or Sonnet 5.5 (R 0.947 to 0.970). On MCP tool tasks, Shellmode costs less than Pi with the server's tools declared directly: R 0.685 on Opus and 0.606 on Sonnet, over 8 tasks. None of these shows a measurable drop in solved runs.

R is Shellmode's cost over stock Pi's: the geometric mean over tasks of the ratio of median costs. "Costs less" or "more" needs R at least 10% from 1 and p < 0.05.

| Shellmode ÷ stock Pi | tasks | Opus 5.5 | Sonnet 5.5 |
|---|--:|--:|--:|
| **default**, all tasks | 28 | 0.957 | 0.970 |
| SWE-rebench | 8 | 1.005 | 1.070 |
| ShellBench | 12 | 1.020 | 1.005 |
| AutomationBench | 8 | 0.829 costs less | 0.832 |
| **codemode**, all tasks | 28 | 0.947 | 0.948 |
| SWE-rebench | 8 | 0.992 | 0.976 |
| ShellBench | 12 | 1.022 | 1.040 |
| AutomationBench | 8 | 0.805 costs less but solves fewer | 0.800 costs less |
| **direct**, AutomationBench | 8 | 0.685 costs less | 0.606 costs less |

A cell without words is no measurable difference. Over 8 or 12 tasks a small difference rarely shows, so it is not evidence that the costs match.

| solved runs | Opus 5.5 | Sonnet 5.5 |
|---|--:|--:|
| Shellmode | 52 of 84 | 43 of 84 |
| default | 55 of 84 | 41 of 84 |
| codemode | 52 of 84 | 41 of 84 |
| Shellmode, beside direct | 11 of 24 | 6 of 24 |
| direct | 8 of 24 | 7 of 24 |

- **default** is Pi with no settings: read, bash, edit and write, plus codemode on a task with an MCP server. **codemode** runs in its one-tool mode. **direct** declares each MCP tool as a Pi tool.
- Pi 1.8.0 at its default thinking, 3 runs per task and setup. No model run chose the tasks. The comparison was pre-registered. Reports: [Opus](bench/results/confirm-opus-5-5-stock-pi/report.md), [Sonnet](bench/results/confirm-sonnet-5-5-stock-pi/report.md), [Opus, direct](bench/results/confirm-opus-5-5-stock-pi-direct/report.md), [Sonnet, direct](bench/results/confirm-sonnet-5-5-stock-pi-direct/report.md).

## Documentation

- [The `shellmode` command](docs/command.md)
- [Configuration](docs/configuration.md)
- [How it works](docs/how-it-works.md)
- [Windows](docs/windows.md)
- [Benchmark](bench/README.md)
- [Contributing](CONTRIBUTING.md)

## License

[GPL-3.0-only](LICENSE)
