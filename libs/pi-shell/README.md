# pi-shell

Use the same shell, working directory, command prefix and environment as Pi's bash tool. This library is for extension authors.

```sh
npm install @holybaechu/pi-shell
```

## Prepare a background process

Inside a tool's `execute` handler, call `bashSpawn` with the current session context. **It doesn't execute the command.**

```ts
import { bashSpawn } from "@holybaechu/pi-shell";

const { shell, command, cwd, env } = await bashSpawn(pi.getSettings(), params.command, ctx);
```

Start `shell.shell` with `shell.args` and pass `command` according to `shell.commandTransport`. The command already includes `shellCommandPrefix`. Use the returned `cwd` and `env` so the child gets Pi's bin directory on `PATH` and the current session's `PI_SESSION_ID`, `PI_MODEL` and other `PI_*` variables.

## Customize Pi's bash tool

If you only need to add a hook, pass `bashToolOptions` to Pi's own tool factory:

```ts
import { createBashToolDefinition } from "@earendil-works/pi-coding-agent";
import { bashToolOptions } from "@holybaechu/pi-shell";

const bash = createBashToolDefinition(ctx.cwd, {
    ...bashToolOptions(pi.getSettings()),
    spawnHook,
});
```

The options include `commandPrefix` and `shellPath`, with `~` and Git Bash paths such as `/c/...` expanded as Pi would expand them.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/libs/pi-shell/LICENSE)
