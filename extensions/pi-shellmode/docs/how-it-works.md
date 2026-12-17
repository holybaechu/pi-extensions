# How it works

```mermaid
sequenceDiagram
    participant M as Model
    participant O as bash tool, Shellmode's override
    participant S as bash
    participant T as shellmode shim
    participant P as Pi
    M->>O: bash call with shellmode fetch fetch --url https://deno.com | grep curl
    O->>O: open a bridge with a random token
    O->>S: run the command, with the shims first on PATH
    S->>T: shellmode fetch fetch --url https://deno.com
    T->>O: token, command and argv, over the bridge
    O->>P: ctx.executeTool("mcp__fetch__fetch", { url: "https://deno.com" })
    P-->>O: the result, after hooks and permission checks
    O-->>T: exit code, stdout and stderr
    T-->>S: stdout, into the pipe to grep
    S-->>O: the shell's output
    O-->>M: the output, capped
```

Shellmode overrides Pi's shell tools, `bash` and, on Windows, `powershell`, and leaves which of them are active to Pi. Each call opens a private bridge, a named pipe on Windows and a socket elsewhere, guarded by a random token. The shell runs with a directory of shims first on `PATH`, so `shellmode` is a command there. Shellmode writes the shims at the session's first shell call, under the `command` option's name, to a temp directory named `shellmode-bin-*`, and removes it when the session ends. Shellmode runs each nested call with `ctx.executeTool()`, so validation, hooks and permission checks apply as they do to the model's own calls. When the shell exits, the bridge closes and aborts the calls still running.

Shellmode also tells Pi which tools a command names, as codemode does: every tool for `shellmode --list`, and else the command's words and the groups they name. So a tool that registers late, such as one from an MCP server that is still connecting, is ready before the command runs. A command that never names `shellmode` waits for nothing.

## Group names

Every call is `shellmode <group> <tool>`. The tools of no namespace are the group `tools`, and each tool namespace, such as an MCP server, is a group of its own. A namespace takes its own name: an MCP server's name as its tools spell it, such as `ci_runs`, or an extension namespace's first alias, or else its name. It takes Pi's namespace name instead, such as `mcp__ci_runs`, when its own name

- is reserved, because it is `tools`, is not one word of letters, digits, `_` and `-`, or starts with `-`,
- is taken by a group named earlier in the session, or
- is wanted by another namespace named at the same time, as that namespace's own name or as its Pi namespace name.

A namespace whose Pi name is reserved or taken too has no group, and requests keep `tool_search` and `codemode`, which still reach its tools. No other word is reserved, so a server named `config` or `install` is the group `config` or `install`.

Shellmode names a namespace the first time it sees it: in a request's tools, in the servers Pi's `mcp_servers` section lists, in a namespace Pi has pending, such as an MCP server's while it connects, or in a shell call. The namespace keeps that name until the session ends, so the description, the section, `--list` and each call agree. Pi's namespace names are unique, and no namespace takes a name another has or wants, so no name runs two things. A tool's name never comes first, so it takes no name from a group.

Requests declare no MCP server's tools, whatever exposure Pi's MCP extension gives them. The shell's description gives each server's group one line, and `shellmode <server> --list` lists its tools. Requests leave out `tool_search` and `codemode`, which `shellmode` replaces, and the tools `tool_search` loaded. Pi's `mcp_servers` system prompt section says to load MCP tools with `tool_search` or call them from codemode, so each request gets it rewritten to list each server by its group and say how `shellmode` runs one. From Pi 1.9 on, Pi lists the servers that codemode reaches in its `codemode` section instead, which says `api()` shows a namespace's tools, and each request gets that section's namespaces rewritten the same way. Once every namespace has a group, the section keeps only those lines: the declarations Pi writes there for codemode scripts and the tools of no namespace go, as the shell's description lists those tools. While a namespace has no group, codemode stays declared and the section stays as Pi wrote it. The session file keeps Pi's text.

## Images

A nested call's images go into the shell call's result, after its text, and `shellmode` prints a line for each instead. A shell call takes at most 4 images and 20 MiB of them, decoded. An image past that, or from a nested call that ends after the shell call, is left out, and its line says so. Pi resizes them as it does any tool's images.

The shell reads text files itself, so Pi's `read` is no direct tool. It is `shellmode tools read --path <file>` instead, which the model uses only for images, such as the file Pi saves an image pasted with ctrl+v to and names in the prompt. It takes `--path` alone, and its image comes back as a nested call's does.

## Output cap

Pi's shell tools keep the last 2,000 lines or 50 KiB of longer output, save all of it to a file, and add a line after it that names the file. Shellmode caps the text the model gets at the same limits by default, so the shell's own output reaches the model as Pi kept it. In place of Pi's line, the model gets one that names the lines it does not see and a command, in the shell's own syntax, that prints them:

```
[Showing lines 1001-3000 of 3000. Lines 1-1000 are in /tmp/pi-bash-3a485f16ad0f72af.log: sed -n 1,1000p /tmp/pi-bash-3a485f16ad0f72af.log]
```

In PowerShell the command is `Get-Content -LiteralPath <file> | Select-Object -First 1000`. A smaller cap keeps less of the end, and its line counts the lines of the same file. When Pi kept all of the output, Shellmode saves it to a file of its own in the temp dir. If no file could be saved, the model gets all Pi kept, and Pi's line that says why.

Each shell's description keeps Pi's words with the default cap, and states a smaller cap's limits in their place.

The cap counts the shorter view of each call's JSON ([Output](command.md#output)). When that view is over the cap and the shell's own output is not, the model gets the shell's output. When both are over, which takes a cap smaller than Pi's, or when Pi cut the output and its view fits, the model gets the end of the view, and the line names no lines, as the view's lines are not the file's: `[Showing the end of the output, with its JSON as a view. Full output, with the JSON as printed: <file>]`. The file always holds the shell's output, never the view.

The exit code, the structured output and the images do not change. The `outputCap` option in [Configuration](configuration.md) changes the limits or turns the cap off.

## Files

| File | Role |
|---|---|
| `src/index.ts` | The extension: the shell overrides and their descriptions |
| `src/settings.ts` | The options: each factory option over the `shellmode` setting over the default |
| `src/command.ts` | Parsing `shellmode`'s arguments, group names, `--help`, `--list` and the description section |
| `src/shims.ts` | The sh and PowerShell shims. The PowerShell one passes arguments through a temp file, so Windows PowerShell 5.1 cannot drop quotes. |
| `src/bridge.ts` | The pipe or socket server of one shell call |
| `src/transport.ts` | How each shell gets its command ([Windows](windows.md)) |
| `src/images.ts` | The images a shell call attaches |
| `src/render.ts` | The shorter view the model reads of a call's printed JSON |
| `src/output-cap.ts` | The output cap |
| `src/dispatcher.mjs` | The client the shims run, in plain JS because Node does not strip types under `node_modules` |
| `src/protocol.mjs` | The environment variables, exit codes and request and reply shapes that the extension and the client share |
