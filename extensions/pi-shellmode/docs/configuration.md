# Configuration

Shellmode needs no configuration. To change it for all projects, edit `~/.pi/agent/settings.json`. A trusted project's `.pi/settings.json` overrides individual keys. Run `/reload` after editing either file.

This example renames the command to `myagent`, keeps two file tools available directly and limits the text the model receives:

```json
{
	"shellmode": {
		"command": "myagent",
		"declare": ["edit", "write"],
		"outputCap": { "maxBytes": 10240, "maxLines": 256 }
	}
}
```

Invalid settings trigger a startup warning and are ignored.

| Option | Default | What it controls |
|---|---|---|
| `command` | `"shellmode"` | Name of the command inside Pi's shell calls. |
| `declare` | `[]` | Tools to expose directly to the model alongside the shell. |
| `outputCap` | 2,000 lines, 50 KiB | How much of the end of each result to show. Set `maxLines`, `maxBytes` or both to positive integers. |

**Command names.** Start with a letter and use only ASCII letters, digits, `_` and `-`. Windows device names such as `con` are reserved. The command shadows programs on `PATH`; Shellmode warns about those collisions but can't detect aliases, functions, builtins or cmdlets that may take precedence.

**Direct tools.** Add `tool_search` or `codemode` to keep them. Declaring a tool doesn't change whether `shellmode` can call it. For example, `edit` and `write` are direct-only. Unknown names have no effect.

**Output limits.** Omitted limits keep their defaults. Set `outputCap` to `false` to disable Shellmode's cap. Pi still truncates first, so raising the limits won't recover output Pi already cut. The result links to the full output when available.

## Pi's SDK

Pass options to `createShellmodeExtension` to override the corresponding settings. In an existing Pi SDK project:

```bash
npm install @holybaechu/pi-shellmode
```

```ts
import {
	createAgentSession,
	createCodemodeExtension,
	createMcpExtension,
	createToolSearchExtension,
	DefaultResourceLoader,
	getAgentDir,
} from "@earendil-works/pi-coding-agent";
import { createShellmodeExtension } from "@holybaechu/pi-shellmode";

const resourceLoader = new DefaultResourceLoader({
	cwd: process.cwd(),
	agentDir: getAgentDir(),
	extensionFactories: [
		createShellmodeExtension({ command: "myagent", declare: ["edit", "write"], outputCap: { maxBytes: 10_240, maxLines: 256 } }),
		// Pi's CLI loads these itself. An SDK session does not.
		createCodemodeExtension(),
		createToolSearchExtension(),
		createMcpExtension(),
	],
});
await resourceLoader.reload();
const { session } = await createAgentSession({ resourceLoader });
await session.bindExtensions({}); // emits session_start, which connects MCP servers
```

Run the example as an ES module with top-level `await`.
