// An extension's key of Pi's settings.json, read by a table of its settings, with one problem line per mistake.

/** One setting: what it must be, in words for the problem line, and its value when it is that, else undefined. */
export interface Setting<T> {
	readonly rule: string;
	readonly parse: (value: unknown) => T | undefined;
}

export type Settings<Config> = { readonly [Key in keyof Config]-?: Setting<Exclude<Config[Key], undefined>> };

export interface Read<Config> {
	readonly config: Config;
	readonly problems: readonly string[];
}

/**
 * Reads `raw`, the `key` setting of Pi's settings, by `settings`, and gives the valid ones to `resolve` for the config.
 * A setting that is not what it must be counts as left out. It, an unknown setting, and a `raw` that is no object each
 * get one line in `problems`, which `owner`, the extension's name, starts.
 */
export function readSettings<Config>(
	owner: string,
	key: string,
	raw: unknown,
	settings: Settings<Config>,
	resolve: (given: Partial<Config>) => Config,
): Read<Config> {
	const given = isRecord(raw) ? raw : {};
	const keys = Object.keys(settings) as (keyof Config & string)[];
	const valid: Partial<Config> = {};
	const invalid: (keyof Config & string)[] = [];
	for (const name of keys) {
		if (given[name] === undefined) continue;
		const value = settings[name].parse(given[name]);
		if (value === undefined) invalid.push(name);
		else valid[name] = value;
	}
	const config = resolve(valid);
	const ignores = `${owner} ignores it.`;
	const problems = [
		...(raw === undefined || isRecord(raw) ? [] : [`${owner}: ${key} must be an object, not ${JSON.stringify(raw)}. ${ignores}`]),
		...invalid.map(
			(name) =>
				`${owner}: ${key}.${name} must be ${settings[name].rule}, not ${JSON.stringify(given[name])}. ${config[name] === undefined ? ignores : `${owner} uses ${JSON.stringify(config[name])}.`}`,
		),
		...Object.keys(given)
			.filter((name) => !Object.hasOwn(settings, name))
			.map((name) => `${owner}: ${key}.${name} is no setting of ${owner}, whose settings are ${keys.join(", ")}. ${ignores}`),
	];
	return { config, problems };
}

export function isRecord(value: unknown): value is Readonly<Record<string, unknown>> {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}
