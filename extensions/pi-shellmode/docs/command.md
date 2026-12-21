# The `shellmode` command

`shellmode` only works inside a shell call made by Pi. Ask the agent to list the available groups first. The [command name](configuration.md) is configurable.

```sh
shellmode --list                         # available groups
shellmode tools --list                   # tools and flags in one group
shellmode tools get_issue --help         # details for an installed issue tracker
shellmode tools get_issue --number 42    # call it
shellmode --json tools get_issue --number 42  # request structured output
```

Use `tools` for extensions without a namespace. Each MCP server has its own group. A missing or unknown group is a usage error.

`--list` shows required flags first and puts optional ones in brackets. It includes choices, defaults and descriptions where available, with descriptions truncated to 120 characters. For example:

```
find_records [--object <str>] [--searchResults <str>] [--object_type <str>]: Find record(s) in Salesforce by field value.
  --object: Salesforce object type. Valid types: Contact, Account, Lead, Opportunity, Campaign, Case, Event, Task, Note,…
  --searchResults (default "first"): "first" for first match, "all" for all matches (default: "first")
```

Use `--help` to see the schema for a JSON flag. Both `--help` and group listings include tool usage notes.

## Servers

```sh
shellmode zapier --list
shellmode zapier google_drive_find_multiple_files --title cash
```

Use the spelling from `shellmode --list`: `ci-runs` usually becomes `ci_runs`, or `mcp__ci_runs` if the short name conflicts. Servers appear while connecting. The first call waits for the server.

### Filter several pages in one call

With the `fetch` MCP server, the agent can search three sites for install commands. The shell filters each response before Pi sends the output to the model.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" alt="A bash loop that calls an MCP fetch tool">
</picture>

## Flags

Both `--key value` and `--key=value` work. Quote values for your shell as usual.

| Schema | Example |
|---|---|
| String or number | `--title 'May budget'`, `--number 42` |
| Boolean | `--comments`, `--comments true`, `--comments false` |
| Object or array | `--filter '{"open":true}'`, `--ids '[1,2]'` |
| Multiple non-null types | Pass JSON, including quotes for a JSON string. |

A nullable scalar still accepts its usual syntax. For nullable flags, `null` always means JSON null, even for a string. If you omit a required flag, Shellmode uses the schema default first, then null if allowed. Otherwise the call fails.

## Output

The tool's text goes to stdout and its errors to stderr.

| Exit | Meaning |
|---|---|
| 0 | The tool succeeded |
| 1 | The tool failed, or a hook blocked it |
| 2 | Usage error. Nothing ran. |
| 3 | `shellmode` ran outside a Shellmode shell call, or after it ended |

### JSON in a pipeline

Pipes, files and shell variables get the exact output. `--json` requests structured output. For MCP tools, Shellmode uses `structuredContent` first, then a single JSON text part, then Pi's entire call result.

The model may see a shorter rendering of a complete JSON object or array printed at the start of a line. For example:

```text
success: true
rows[2]{id,cells.Name} (every row also has sheet=ws_1, bold=false):
  r1,Ada
  r2,"Lin, Jo"
message:
  subject: Re: Budget
  files|fromjson[1]: a.txt
```

- Objects with matching keys in the same order form a table when there are at least two rows. Nested keys become dotted columns. Constant columns move to the header, except that at least one column remains in the rows.
- Outside tables, `|fromjson` marks a single-line string parsed as a nonempty JSON object or array. Duplicate or integer-like keys prevent this formatting because parsing could lose or reorder keys.
- Printing the same result again in the same shell call, even from a variable or file, can produce the same view. Partial results stay as printed.

The [output cap](how-it-works.md#output-cap) applies to the compact view. If only the original fits, the model gets the original. If neither fits, it gets the end of the view and a path to the original output, or the full view if saving fails.

### Images and built-in tools

Use `shellmode tools read --path screenshot.png` for images. Pi attaches up to four images totaling at most 20 MiB per shell call. Text markers identify attached and omitted images. Images don't count toward the text cap.

Use shell commands for text files. `shellmode` doesn't expose `ls`, `grep`, `find`, `edit`, `write`, `bash`, `powershell` or `codemode` as nested commands.

## What the model sees

Shellmode adds a section to each shell's description. With one extension tool, `get_issue`, and the MCP server `zapier`, the `bash` description ends with this:

```text
In this shell, `shellmode` runs Pi tools, so tool calls mix with pipes, loops, and other CLIs.
- `shellmode <group> <tool> --key value`, with the flags each tool lists, below or in `shellmode <group> --list`. `<json>` flags take JSON.
- `shellmode <group> <tool> --help` describes a tool. `shellmode --json <group> <tool> ...` prints its structured output as JSON.
- A call's JSON result is shown compactly wherever the output prints it whole. Pipes, files and variables hold the exact JSON.
- Errors go to stderr with a nonzero exit code. `shellmode` works only while this bash call runs.
- Run independent calls in parallel with `&` and `wait`.
Groups:
- tools (1 tool):
  - get_issue --number <int> [--comments]: Get an issue from the tracker.
    - Pass the issue number without a leading #.
- zapier (6 tools): Zapier actions
```

The description lists unnamespaced tools individually, including usage notes for hidden tools. Other groups get one line each, regardless of the number of tools on the server. PowerShell uses its own syntax.

Each shell result ends with a line that gives the exit code, how long the command ran and how many characters of output the model got, such as `[exit 0 · 0.3s · 2.1k chars]`. Seeing what each read cost, the model can cap the next one.
