// pi-pstack's settings: the `pstack` key of Pi's settings.json, where Cursor has `~/.cursor/rules/pstack-models.mdc`.

/**
 * `routing` adds the instruction that sends larger tasks through poteto-mode: on when left out.
 * `models` maps each role, by the label poteto-mode uses, to a model or, for a panel, a list of models.
 * `defaults` and `budget` record what `/setup-pstack` last wrote, as the rule's `# defaults` and `# budget` lines do.
 */
export interface PstackSettings {
	readonly routing: boolean;
	readonly defaults?: number;
	readonly budget?: string;
	readonly models: Readonly<Record<string, string | readonly string[]>>;
}

const isRecord = (value: unknown): value is Readonly<Record<string, unknown>> => typeof value === "object" && value !== null && !Array.isArray(value);
const isModels = (value: unknown): value is string | readonly string[] =>
	(typeof value === "string" && value !== "") || (Array.isArray(value) && value.length > 0 && value.every((m) => typeof m === "string" && m !== ""));

const RULES = {
	routing: "true or false",
	defaults: "a whole number",
	budget: "a string",
	models: "an object that maps each role to a model or a list of models",
} as const;

/** The settings in `raw`, the `pstack` key of Pi's settings. A setting that is not what it must be counts as left out, and gets one line in `problems`. */
export function parseSettings(raw: unknown): { readonly settings: PstackSettings; readonly problems: readonly string[] } {
	const given = isRecord(raw) ? raw : {};
	const { routing, defaults, budget, models } = given;
	const valid = {
		routing: routing === undefined || typeof routing === "boolean",
		defaults: defaults === undefined || Number.isSafeInteger(defaults),
		budget: budget === undefined || typeof budget === "string",
		models: models === undefined || (isRecord(models) && Object.values(models).every(isModels)),
	};
	const settings: PstackSettings = {
		routing: valid.routing && routing === false ? false : true,
		defaults: valid.defaults ? (defaults as number | undefined) : undefined,
		budget: valid.budget ? (budget as string | undefined) : undefined,
		models: valid.models && models !== undefined ? (models as PstackSettings["models"]) : {},
	};
	const problems = [
		...(raw === undefined || isRecord(raw) ? [] : [`pi-pstack: pstack must be an object, not ${JSON.stringify(raw)}. pi-pstack ignores it.`]),
		...(Object.keys(RULES) as (keyof typeof RULES)[]).filter((key) => !valid[key]).map((key) => `pi-pstack: pstack.${key} must be ${RULES[key]}, not ${JSON.stringify(given[key])}. pi-pstack ignores it.`),
		...Object.keys(given)
			.filter((key) => !Object.hasOwn(RULES, key))
			.map((key) => `pi-pstack: pstack.${key} is no setting of pi-pstack, whose settings are ${Object.keys(RULES).join(", ")}. pi-pstack ignores it.`),
	];
	return { settings, problems };
}

/** The model sheet the skills read, in the shape of Cursor's rule, or undefined when the settings choose no model. */
export function renderSheet({ defaults, budget, models }: PstackSettings): string | undefined {
	const roles = Object.entries(models);
	if (defaults === undefined && budget === undefined && roles.length === 0) return undefined;
	return [
		"# pstack model configuration, from the `pstack` key of Pi's settings.json. One line per role. A role without a line takes the skill default.",
		"# `inherit-parent` or `auto` as a value: the role runs on the parent session's model (omit the subagent `model`). Alias entries in a panel list still count toward its fan-out.",
		...(defaults === undefined ? [] : [`# defaults: ${defaults}`]),
		...(budget === undefined ? [] : [`# budget: ${budget}`]),
		...roles.map(([role, value]) => `${role}: ${typeof value === "string" ? value : value.join(", ")}`),
	].join("\n");
}
