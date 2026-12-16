// Shellmode's options: the factory's, over the `shellmode` key of Pi's settings.json, over the defaults.
import { isRecord, type Read, readSettings, type Settings } from "@holybaechu/pi-settings";
import { DEFAULT_OUTPUT_CAP, type OutputCap } from "./output-cap.ts";

/**
 * `command` names the command that runs the other tools: `shellmode` when left out.
 * Requests declare the active shell tools and the tools named in `declare`, and leave out Pi's file tools, whose work the
 * shell does, and the tools the command calls or replaces. Every tool stays active, so the command reaches the tools it
 * calls whether hidden or declared. A name that matches no active tool does nothing.
 * `outputCap` caps the text each shell call returns to the model (src/output-cap.ts): {@link DEFAULT_OUTPUT_CAP} when
 * left out, other limits, each one left out keeping its default, or `false` for none.
 */
export interface ShellmodeOptions {
	readonly command?: string;
	readonly declare?: readonly string[];
	readonly outputCap?: Partial<OutputCap> | false;
}

export interface ShellmodeConfig {
	readonly command: string;
	readonly declare: readonly string[];
	readonly outputCap: OutputCap | false;
}

const DEFAULTS: ShellmodeConfig = { command: "shellmode", declare: [], outputCap: DEFAULT_OUTPUT_CAP };

/** One shell word that starts with a letter, as PowerShell reads `1gb-2` as a number, and a file name everywhere. */
const COMMAND_NAME = /^[A-Za-z][\w-]*$/;

/** The device names that Windows gives no file, in lower case. */
const DEVICES = new Set(["con", "prn", "aux", "nul", ..."123456789".split("").flatMap((digit) => [`com${digit}`, `lpt${digit}`])]);

export function isCommandName(name: unknown): name is string {
	return typeof name === "string" && COMMAND_NAME.test(name) && !DEVICES.has(name.toLowerCase());
}

const SETTINGS: Settings<ShellmodeConfig> = {
	command: {
		rule: "one word of letters, digits, _ and - that starts with a letter, and no Windows device name",
		parse: (value) => (isCommandName(value) ? value : undefined),
	},
	declare: {
		rule: "a list of tool names",
		parse: (value) => (Array.isArray(value) && value.every((name) => typeof name === "string") ? value : undefined),
	},
	outputCap: { rule: "false, or an object with a positive whole maxBytes, maxLines or both", parse: parseOutputCap },
};

/**
 * Each option from `options` when it is set, else from `raw`, the `shellmode` key of Pi's settings, else its default. A
 * setting that is not what it must be counts as left out, and gets one line in `problems`.
 */
export function resolveConfig(options: ShellmodeOptions, raw: unknown): Read<ShellmodeConfig> {
	return readSettings("Shellmode", "shellmode", raw, SETTINGS, (given) => ({
		command: options.command ?? given.command ?? DEFAULTS.command,
		declare: options.declare ?? given.declare ?? DEFAULTS.declare,
		outputCap: withDefaults(options.outputCap) ?? given.outputCap ?? DEFAULTS.outputCap,
	}));
}

/** Pi merges a project's settings into the global ones key by key, so either file can give one limit of the two. */
function parseOutputCap(value: unknown): OutputCap | false | undefined {
	if (value === false) return false;
	if (!isRecord(value)) return undefined;
	const { maxBytes = DEFAULT_OUTPUT_CAP.maxBytes, maxLines = DEFAULT_OUTPUT_CAP.maxLines, ...rest } = value;
	return isLimit(maxBytes) && isLimit(maxLines) && Object.keys(rest).length === 0 ? { maxBytes, maxLines } : undefined;
}

/** An outputCap option keeps the default of each limit it leaves out, as the setting does. */
function withDefaults(cap: Partial<OutputCap> | false | undefined): OutputCap | false | undefined {
	return cap && { maxBytes: cap.maxBytes ?? DEFAULT_OUTPUT_CAP.maxBytes, maxLines: cap.maxLines ?? DEFAULT_OUTPUT_CAP.maxLines };
}

function isLimit(value: unknown): value is number {
	return typeof value === "number" && Number.isSafeInteger(value) && value > 0;
}
