# pi-settings

Reads a Pi extension's key of `settings.json` from a table of its settings. Each mistake gets one line the extension can show as a warning.

```ts
import { readSettings, type Settings } from "@holybaechu/pi-settings";

interface Config {
	readonly command: string;
}

const SETTINGS: Settings<Config> = {
	command: { rule: "a word", parse: (value) => (typeof value === "string" && /^\w+$/.test(value) ? value : undefined) },
};

export default function (pi: ExtensionAPI) {
	pi.on("session_start", (_event, ctx) => {
		const { config, problems } = readSettings("My extension", "myext", pi.getSettings().myext, SETTINGS, (given) => ({ command: given.command ?? "run" }));
		for (const problem of problems) ctx.ui.notify(problem, "warning");
	});
}
```

A setting that fails its `parse` counts as left out. `resolve` gets only the valid settings and returns the config, so it decides each default and anything that overrides a setting. `problems` has one line for each of these:

- a value of the key that is no object
- a setting that is not what its `rule` says, ending with the value the config took, or that the extension ignores it
- a setting the table does not name

## License

[GPL-3.0-only](https://github.com/holybaechu/pi-extensions/blob/main/packages/pi-settings/LICENSE)
