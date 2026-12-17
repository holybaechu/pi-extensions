# pi-shell

Tells a Pi extension what Pi's bash tool would run, so the extension's own shell commands run the same way: in the shell from `shellPath`, after `shellCommandPrefix`, and with the env Pi gives its shells.

```ts
import { bashSpawn, bashToolOptions } from "@holybaechu/pi-shell";

// A process of your own, such as one that outlives the tool call.
const { shell, command, cwd, env } = await bashSpawn(pi.getSettings(), params.command, ctx);

// Or Pi's bash tool itself, with the user's shell and prefix.
const bash = createBashToolDefinition(ctx.cwd, { ...bashToolOptions(pi.getSettings()), spawnHook });
```

- `bashToolOptions(settings)` gives the `shellPath` and `commandPrefix` options of Pi's own bash tool. It expands a `shellPath` that starts with `~`, or Git Bash's `/c/...` form, as Pi does.
- `bashSpawn(settings, command, ctx)` asks Pi's bash tool what it would spawn for `command` in the tool call's session, and runs nothing. It returns the `ShellConfig` of the shell, and the command, cwd and env Pi would hand it. The command starts with the settings' prefix. The env has Pi's bin dir on PATH and this session's `PI_SESSION_ID`, `PI_MODEL` and the other `PI_*` variables, not those of a Pi that started this one. Start `shell.shell` with `shell.args`, and hand it the command as `shell.commandTransport` says.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/libs/pi-shell/LICENSE)
