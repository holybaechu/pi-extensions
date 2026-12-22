# Changelog

## [2.0.0]

Shellmode's own text takes fewer tokens. What other commands print is unchanged. On 40 new AutomationBench tasks it cost 5% less than 1.0.0 on Opus 5.5 and 7% less on Sonnet 5.5, with no significant difference in solves. On 20 coding and shell tasks the cost did not differ significantly.

- **Breaking:** `shellmode <group> --list` and `shellmode <group> <tool> --help` state each flag once. `*` marks a required flag, `=` gives a default, and a flag with no type takes a string. A flag with a description has its own line, and the others follow the tool's name. On the MCP servers of 40 AutomationBench tasks, `--list` takes 34% fewer tokens and `--help` 32% fewer.
- **Breaking:** `shellmode --list` prints each group as `zapier (8 tools): <summary>`.
- An MCP server that connects after the first request no longer makes Pi send the whole shell description again. Its line is there from the first request on and stays the same, without a tool count.
- Requests leave out Pi's `mcp_servers` and `codemode` prompt sections once the shell's description lists every server they name.
- The Shellmode section is shorter, and is a single line when Pi's `read` is the only tool `shellmode` can run, as in a session with no MCP servers or extension tools.
- The compact view of a call's JSON indents by one space, not two.
- The line after cut output names the saved file once: `[Showing lines 1001-3000 of 3000. Lines 1-1000: sed -n 1,1000p <file>]`.

## [1.0.0]

- The `shellmode` command, its `--list`, `--help` and `--json` output, and its settings are stable: a change that breaks them now takes a major version. The code is 0.3.0's.
- The README gives the benchmark that backs it. On 40 AutomationBench tasks no model run chose, shellmode cost 19-25% less than Pi's default tools and codemode and about half as much as MCP tools declared directly, on Sonnet 5.5 and Opus 5.5, while solving no fewer. On coding and shell tasks it cost the same as both.
- The README says Pi 1.10.0 or later, as the peer dependency has since 0.2.2. It said 1.7.0.

## [0.3.0]

- `shellmode tools read --path <file>` shows the model an image file, such as one pasted with ctrl+v, whose path is all the prompt holds. Shellmode hid Pi's `read` and could not run it, so the model could not see pasted images. The shell's description lists `read` for images alone, with `--path` as its only flag, and the shell still reads text. A session with no other tool for `shellmode` now gets its section, which lists `read`, rather than Pi's bash description alone.

## [0.2.4]

- Shellmode takes the shell path and command prefix of Pi's bash tool from `@holybaechu/pi-shell`, a new dependency. The shell it runs is unchanged.

## [0.2.3]

- The shell's description counts the deferred tools of no namespace that `tool_search` has not loaded, as `- tools (12 tools, 1 unlisted)`, and lists them only in `shellmode tools --list`, as codemode names no deferred tool. A tool that an extension registers deferred to keep it from the model, such as pi-subagents' `subagent_launch`, no longer shows its flags and description there.

## [0.2.2]

- Its peer dependency on Pi is `>=1.10.0`, the oldest Pi its tests pass on, rather than any version. npm warns when you install it into an older Pi.

## [0.2.1]

- Shellmode reads its settings with `@holybaechu/pi-settings`, a new dependency. Its warnings are unchanged.

## [0.2.0]

- The package is `@holybaechu/pi-shellmode` on npm.
- `shellmode <group> --list` shows under each tool's line what each flag's schema says of it: its description, cut at 120 characters, its default, and choices too long for the tool's line. The shell's description does not grow.
- When the output cap or Pi cuts a shell call's output, the line after it names the lines left out and gives a command, in the shell's syntax, that prints them from the saved file: `[Showing lines 1001-3000 of 3000. Lines 1-1000 are in <file>: sed -n 1,1000p <file>]`. It takes the place of Pi's own line. When the model sees a view of the JSON, the line names the file and says it holds the JSON as printed.
- The output cap defaults to Pi's own limits, 2,000 lines or 50 KiB, and keeps the end of longer output, as Pi does, not its start and end. It used to cut at 256 lines or 10 KiB, and the model often read the cut middle again.
- The bash and powershell descriptions name the session's directory and say never to begin a command with a `cd` to it, and the system prompt's rules say so too. Saying that a `cd` lasts only for its call did not stop models from running `cd` there first.
- On Pi 1.10, the first `shellmode <server>` call waits for an MCP server that is still connecting, as it does on earlier Pi. It failed with `unknown group`.
- `shellmode` works in a standalone Pi, the one Bun-compiled binary. It used to start Pi's own CLI, which printed `Unknown option` or hung.
- `shellmode` replaces `tool`, with no alias. Every call is `shellmode <group> <tool> --key value`: the tools of no namespace are the group `tools`, and each MCP server or other namespace is a group of its own. `shellmode --list` lists the groups, and `shellmode <group> --list` a group's tools.
- A tool's name without its group, such as `shellmode get_issue`, is a usage error that lists the groups.
- `tool <name> -`, which read every argument as one JSON object on stdin, is gone. Flags pass every argument, and a lone `-` is a usage error.
- `shellmode` hands nothing to another program. A flag it does not own, such as `--version`, is a usage error.
- A group goes by its server's or namespace's own name, or by Pi's namespace name, such as `mcp__zapier`, when that name is `tools` or another group's. A group keeps its name for the whole session.
- The `command` option gives the command another name. Shellmode warns at session start when a program of that name is on `PATH`, because the command hides it in shell calls.
- A required flag can be left out when its schema declares a `default`, and the tool gets the default, or else when its schema accepts null, and the tool gets null. `--help` shows each default.
- A flag whose schema is a string, integer, number or boolean, or null, takes that type, so `--title cash` needs no JSON quotes. Where a flag's schema accepts null, `null` sends null.
- Images in a nested call's result reach the model with the shell call's result, at most 4 images and 20 MiB per shell call.
- `shellmode` does not call Pi's `edit` and `write`, and their stdin forms are gone. The model edits files with the shell, and `declare` keeps `edit` or `write` as a tool of its own.
- Until a deferred or codemode MCP server connects, a session with no other tool to call gets no Shellmode section.
- Each namespace, such as an MCP server, gets one line in the shell's description, however Pi exposes its tools.
- The Shellmode section of each shell's description is shorter. It no longer mentions `--key=value`, bare booleans, the exit codes, background jobs or `xargs -P`, which all still work.
- `shellmode <group> --list` shows each tool's flags, as the shell's description does, and it and `shellmode <group> <tool> --help` show each tool's usage notes.
- `shellmode <group> <tool> --help` shows the schema of each flag that takes JSON.
- Requests leave out `tool_search`, `codemode` and the tools `tool_search` loaded, because `shellmode` reaches them. `declare` keeps them.
- Pi's `mcp_servers` system prompt section lists each server by its group and says how `shellmode` runs it, instead of pointing at `tool_search` and codemode.
- On Pi 1.9 and later, Pi's `codemode` system prompt section lists each namespace, such as an MCP server, by its group and says how `shellmode` runs it, instead of pointing at `api()`. Once every namespace has a group, the section leaves out the tool declarations Pi writes there for codemode scripts, and its line of the tools of no namespace, which the shell's description lists.
- When a shell call times out or is aborted after Pi cut its output, the output cap's line names the file Pi saved, which holds all of it, not a file holding only what Pi kept. When Pi could not save the file, the model gets all Pi kept.
- Each shell's description states a smaller output cap's limits. It used to state only Pi's 2,000 lines or 50KB, even when the cap cut earlier.
- When the PowerShell shim's request file cannot be read, `shellmode` prints one line and exits 3, not a stack trace and exit 1.
- Pi's settings set Shellmode's options under `shellmode`, in `~/.pi/agent/settings.json` or a trusted project's `.pi/settings.json`. An option passed to `createShellmodeExtension` wins over the setting.
- An SDK agent imports `createShellmodeExtension` from `@holybaechu/pi-shellmode`. The path `pi-shellmode/src/index.ts` no longer resolves.
- The package ships compiled JavaScript and type declarations, so an SDK agent imports it in plain Node and a TypeScript project without `allowImportingTsExtensions`. Pi itself loads `src/index.ts`.
- A call's JSON object or array that reaches the shell's output whole, at the start of a line, reaches the model as a view when that is shorter, such as a table for an array of objects and a field's string that holds JSON shown parsed. Pipes, files and captures get the exact text, and printing them later in the same shell call shows the view too. When the view is over the output cap and the shell's own text is not, the model gets the shell's text, and the cap's file always holds the shell's text.
- `--json` prints an MCP tool's data, its own `structuredContent` or else the JSON its one text part holds as the server wrote it, instead of Pi's whole call result. A result with neither, as when its text is not JSON or it has several parts, still prints Pi's whole call result.

## [0.1.0]

First release.

- `tool` runs Pi tools from bash and PowerShell, with flags from each tool's schema, JSON on stdin, and search/replace blocks for `edit`.
- The model sees only its shells. `declare` keeps chosen tools declared as well.
- Shell output over 256 lines or 10 KiB keeps its start and end, and names a file with all of it.
