<h1 align="center">pi-shellmode</h1>

<p align="center">Call Pi tools from the shell. Pipe them, loop them, run them in parallel.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/@holybaechu/pi-shellmode"><img alt="npm version" src="https://img.shields.io/npm/v/@holybaechu/pi-shellmode"></a>
  <a href="https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/LICENSE"><img alt="License: GPL-3.0-only" src="https://img.shields.io/badge/license-GPL--3.0--only-blue"></a>
  <a href="https://pi.dev"><img alt="Pi 1.10.0 or later" src="https://img.shields.io/badge/pi-1.10.0%2B-6f42c1"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/holybaechu/pi-extensions/main/extensions/pi-shellmode/docs/assets/hero-dark.svg">
  <img src="https://raw.githubusercontent.com/holybaechu/pi-extensions/main/extensions/pi-shellmode/docs/assets/hero-light.svg" alt="A bash loop that calls an MCP fetch tool">
</picture>

The model gets one tool, its shell, and edits files with it. Your extensions' tools and MCP servers become `shellmode` commands inside it. Above, one bash call loops over three homepages, fetches each with the `fetch` server, and greps out the install lines. Each call still goes through Pi's hooks and permission checks.

## Try it

```bash
pi -e npm:@holybaechu/pi-shellmode        # this session only
pi install npm:@holybaechu/pi-shellmode   # every session
```

You need Pi 1.10.0 or later. On Windows, Pi's `bash` is Git Bash. To use PowerShell instead, run `pi --tools +powershell,-bash`.

## Benchmark

Each mode ran the same tasks 3 times on Claude Sonnet 5.5 and Opus 5.5, under rules registered before the runs. R is shellmode's median cost over the other mode's, taken per task and averaged as a geometric mean. A win needs R ≤ 0.90 at p < 0.05, without shellmode solving fewer tasks.

On 40 [AutomationBench](https://github.com/zapier/AutomationBench) tasks, which reach business apps through an MCP server, shellmode cost the least of five modes on both models:

| Shellmode vs | Sonnet 5.5 | Opus 5.5 |
|---|---|---|
| Pi's default tools | R 0.75, win | R 0.81, win |
| Codemode | R 0.76, win | R 0.81, win |
| MCP tools declared directly | R 0.52, win | R 0.52, win |
| [Freehand](https://github.com/microsoft/FreeHand) | R 0.76, win | R 0.78, but it solved 49 runs to shellmode's 39 |

On 20 SWE-rebench and ShellBench tasks, shellmode's cost and solves differed from Pi's default tools, codemode and Freehand by no more than chance on both models. Freehand leaned cheaper there, by 14% on Opus's ShellBench tasks. [#22](https://github.com/holybaechu/pi-extensions/issues/22) tracks both gaps to Freehand.

The [reports](https://github.com/holybaechu/pi-extensions/tree/764309ff5375/extensions/pi-shellmode/bench/results) give every arm's cost, tokens and solves. [How the bench works](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/README.md).

## Documentation

- [The `shellmode` command](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/command.md)
- [Configuration](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/configuration.md)
- [How it works](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/how-it-works.md)
- [Windows](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/docs/windows.md)
- [Benchmark](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/bench/README.md)
- [Contributing](https://github.com/holybaechu/pi-extensions/blob/main/CONTRIBUTING.md)

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/extensions/pi-shellmode/LICENSE)
