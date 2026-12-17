import {
	type BashSpawnContext,
	type BashToolOptions,
	createBashToolDefinition,
	getShellConfig,
	SettingsManager,
	type ShellConfig,
} from "@earendil-works/pi-coding-agent";

/** The context Pi gives a tool's `execute`. */
export type ToolContext = Parameters<ReturnType<typeof createBashToolDefinition>["execute"]>[4];

/** The keys of Pi's settings that its bash tool reads, as `pi.getSettings()` returns them. */
export interface BashSettings {
	readonly shellPath?: string;
	readonly shellCommandPrefix?: string;
}

/** The options that give `createBashToolDefinition` the shell and command prefix of Pi's own bash tool. */
export function bashToolOptions(settings: BashSettings): Pick<BashToolOptions, "shellPath" | "commandPrefix"> {
	// Pi's own bash reads the setting through SettingsManager, which expands `~` and Git Bash's `/c/...` form.
	return { shellPath: SettingsManager.inMemory({ shellPath: settings.shellPath }).getShellPath(), commandPrefix: settings.shellCommandPrefix };
}

/** A process that Pi's bash tool would start: its shell, and the command, cwd and env it hands that shell. */
export interface BashSpawn extends BashSpawnContext {
	readonly shell: ShellConfig;
}

/**
 * What Pi's bash tool would spawn for `command` in this session, without running it: the command after the settings'
 * prefix, and the env with Pi's bin dir on PATH and the session's `PI_*` variables. It asks Pi's own bash tool, so it
 * follows any change to how Pi builds them.
 */
export async function bashSpawn(settings: BashSettings, command: string, ctx: ToolContext): Promise<BashSpawn> {
	const options = bashToolOptions(settings);
	let spawn: BashSpawnContext | undefined;
	const bash = createBashToolDefinition(ctx.cwd, {
		...options,
		operations: {
			async exec(command, cwd, { env }) {
				spawn = { command, cwd, env: env ?? process.env };
				return { exitCode: 0 };
			},
		},
	});
	await bash.execute("", { command }, undefined, undefined, ctx);
	if (!spawn) throw new Error("Pi's bash tool ran no command");
	return { ...spawn, shell: getShellConfig(options.shellPath) };
}
