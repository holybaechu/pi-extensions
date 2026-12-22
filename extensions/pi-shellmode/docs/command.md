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

`--list` states each flag once. `*` marks a required flag, `=` gives a default, and a flag with no type takes a string. Flags with a description get their own line; the others follow the tool's name. Descriptions are truncated to 120 characters. For example:

```
find_records --object_type: Find record(s) in Salesforce by field value.
  --object: Salesforce object type. Valid types: Contact, Account, Lead, Opportunity, Campaign, Case, Event, Task, Note,…
  --searchResults="first": "first" for first match, "all" for all matches
```

Use `--help` for one tool, with full descriptions and the schema of each JSON flag. Both `--help` and group listings include tool usage notes.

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
In this shell, `shellmode <group> <tool> --key value` runs a Pi tool, and mixes with pipes, loops, and other CLIs.
- `shellmode <group> --list` lists a group's tools and flags, and `shellmode <group> <tool> --help` describes a tool. `*` marks a required flag, `=` gives a default, and a flag with no type takes a string.
- A JSON result shows compactly where the output prints it whole. Pipes, files and variables hold the exact JSON. `shellmode --json <group> <tool> ...` prints structured output as JSON.
- Errors go to stderr with a nonzero exit code. `shellmode` works only while this bash call runs.
- Run independent calls in parallel with `&` and `wait`.
Groups:
- tools:
  - read --path*: Shows you an image file (jpg, png, gif or webp), such as a pasted one. Read text files with the shell.
  - get_issue --number* <int> --comments <bool>: Get an issue from the tracker.
    - Pass the issue number without a leading #.
- zapier: Zapier actions
```

The description lists unnamespaced tools individually, including usage notes for hidden tools. Other groups get one line each, from the first request on, even while their server connects. With no tools but Pi's `read`, the section is a single line about images. PowerShell uses its own syntax.
