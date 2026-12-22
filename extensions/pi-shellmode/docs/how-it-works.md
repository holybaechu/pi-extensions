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

## Lifetime of a shell call

Shellmode wraps whichever shells Pi enables: `bash`, or `powershell` on Windows. On first use it writes command shims to a temporary `shellmode-bin-*` directory, which it removes at session end.

1. **Before execution**, Shellmode tells Pi which tools the command may need. `shellmode --list` waits for all tools, a named group waits for its tools, and ordinary shell commands don't wait for MCP servers.
2. **During execution**, the shim directory comes first on `PATH`. A random token protects a private socket (a named pipe on Windows). The shim sends arguments over that connection to the extension, which calls `ctx.executeTool()`. Pi validates arguments, runs hooks and checks permissions.
3. **On exit**, the extension closes the connection and aborts unfinished nested calls. Use `wait` after starting parallel calls in bash.

## Group names

Tools without a namespace belong to `tools`. For an MCP server, Shellmode uses the server name as it appears in tool IDs, such as `ci_runs`. For other namespaces it tries the first alias, then the namespace name.

A group name must match `^\w[\w-]*$` and can't be `tools`. If the name is invalid, already assigned or claimed by multiple namespaces at once, Shellmode tries Pi's full name, such as `mcp__ci_runs`. If that also fails, the namespace has no shell group. Pi keeps `tool_search` and `codemode` available to reach those tools.

Names are stable for the session. A pending server can reserve its name before it connects. Tool names never compete with group names because the first argument always names a group.

## What the model receives

By default, Shellmode replaces direct MCP tool declarations with a one-line listing per server. A group's line stays as the first request sent it, so a server that connects later doesn't cause the description to be sent again. `shellmode --list` shows each group's current summary and tool count, and `shellmode <group> --list` its tools.

The shell description replaces Pi's `mcp_servers` and `codemode` prompt sections once it lists every namespace they name. Until then, the sections name each group instead. If any namespace lacks a group, Shellmode preserves the original `codemode` section. These changes apply to each request, not the saved transcript. Use [`declare`](configuration.md) to keep selected tools available directly.

## Images

`shellmode tools read --path <file>` gives the model access to image files, including pasted images. Pi attaches images after the shell's text and resizes them as usual. A text marker identifies each attachment or explains why it was omitted. The limits are four images and 20 MiB decoded per shell call. Images that arrive after the shell exits can't be attached.

## Output cap

Pi saves long output to a file and returns the last 2,000 lines or 50 KiB. Shellmode uses the same limits by default and adds a command for reading the missing lines:

```
[Showing lines 1001-3000 of 3000. Lines 1-1000: sed -n 1,1000p /tmp/pi-bash-3a485f16ad0f72af.log]
```

PowerShell uses `Get-Content -LiteralPath <file> | Select-Object -First 1000`. With a smaller [configured cap](configuration.md), Shellmode reuses Pi's file or saves its own if Pi didn't truncate. If saving fails, the model receives everything Pi kept.

The file always contains raw shell output. When the model sees a truncated [compact JSON view](command.md#output), the notice omits line numbers because they wouldn't match the file. The cap never changes the exit code, structured output or images.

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
