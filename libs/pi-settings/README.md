# pi-settings

Validate your extension's section of Pi's `settings.json`. You supply a parser for each option and a function that fills in defaults. `readSettings` returns the resolved configuration and a warning for each problem.

```sh
npm install @holybaechu/pi-settings
```

This extension accepts a single word for `myext.command` and defaults to `run`:

```ts
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { readSettings, type Settings } from "@holybaechu/pi-settings";

interface Config {
	readonly command: string;
}

const SETTINGS: Settings<Config> = {
	command: {
		rule: "a word",
		parse: (value) => typeof value === "string" && /^\w+$/.test(value) ? value : undefined,
	},
};

export default function (pi: ExtensionAPI) {
	pi.on("session_start", (_event, ctx) => {
		const { problems } = readSettings("My extension", "myext", pi.getSettings().myext, SETTINGS, (given) => ({
			command: given.command ?? "run",
		}));
		for (const problem of problems) ctx.ui.notify(problem, "warning");
	});
}
```

For `{"myext":{"command":42}}`, the resolved `config.command` is `"run"` and `problems` contains:

```text
My extension: myext.command must be a word, not 42. My extension uses "run".
```

Return `undefined` from `parse` to reject a value. The resolver receives valid settings only. Unknown keys and a non-object section also produce warnings. A missing section uses the defaults without a warning.

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/libs/pi-settings/LICENSE)
