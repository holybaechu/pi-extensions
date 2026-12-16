// pi-pstack's settings: the `pstack` key of Pi's settings.json, where Cursor has `~/.cursor/rules/pstack-models.mdc`.
import { isRecord, type Read, readSettings, type Settings } from "@holybaechu/pi-settings";

/**
 * `routing` adds the instruction that sends larger tasks through poteto-mode: on when left out.
 * `models` maps each role, by the label poteto-mode uses, to a model or, for a panel, a list of models.
 * `defaults` and `budget` record what `/setup-pstack` last wrote, as the rule's `# defaults` and `# budget` lines do.
 */
export interface PstackSettings {
	readonly routing: boolean;
	readonly defaults?: number;
	readonly budget?: string;
	readonly models?: Readonly<Record<string, string | readonly string[]>>;
}

const isModels = (value: unknown): value is string | readonly string[] =>
	(typeof value === "string" && value !== "") || (Array.isArray(value) && value.length > 0 && value.every((m) => typeof m === "string" && m !== ""));

const SETTINGS: Settings<PstackSettings> = {
	routing: { rule: "true or false", parse: (value) => (typeof value === "boolean" ? value : undefined) },
	defaults: { rule: "a whole number", parse: (value) => (Number.isSafeInteger(value) ? (value as number) : undefined) },
	budget: { rule: "a string", parse: (value) => (typeof value === "string" ? value : undefined) },
	models: {
		rule: "an object that maps each role to a model or a list of models",
		parse: (value) => (isRecord(value) && Object.values(value).every(isModels) ? (value as NonNullable<PstackSettings["models"]>) : undefined),
	},
};

/** The settings in `raw`, the `pstack` key of Pi's settings. A setting that is not what it must be counts as left out, and gets one line in `problems`. */
export function parseSettings(raw: unknown): Read<PstackSettings> {
	return readSettings("pi-pstack", "pstack", raw, SETTINGS, (given) => ({ ...given, routing: given.routing ?? true }));
}

/** The model sheet the skills read, in the shape of Cursor's rule, or undefined when the settings choose no model. */
export function renderSheet({ defaults, budget, models }: PstackSettings): string | undefined {
	const roles = Object.entries(models ?? {});
	if (defaults === undefined && budget === undefined && roles.length === 0) return undefined;
	return [
		"# pstack model configuration, from the `pstack` key of Pi's settings.json. One line per role. A role without a line takes the skill default.",
		"# `inherit-parent` or `auto` as a value: the role runs on the parent session's model (omit the subagent `model`). Alias entries in a panel list still count toward its fan-out.",
		...(defaults === undefined ? [] : [`# defaults: ${defaults}`]),
		...(budget === undefined ? [] : [`# budget: ${budget}`]),
		...roles.map(([role, value]) => `${role}: ${typeof value === "string" ? value : value.join(", ")}`),
	].join("\n");
}
