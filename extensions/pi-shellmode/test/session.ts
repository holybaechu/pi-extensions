// A real Pi session for tests: a faux model that issues one tool call per prompt, real shells, no discovered resources.
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { type JsonObject, type Message, type Tool, type ToolResultMessage, fauxAssistantMessage } from "@earendil-works/pi-ai";
import { type AgentSession, createMcpExtension, type ExtensionAPI, type ExtensionFactory } from "@earendil-works/pi-coding-agent";
import { callTool, openSession as openTestSession, systemText } from "@holybaechu/pi-test";
import { Type } from "typebox";
import type { Shell } from "../src/command.ts";
import { splitFooter } from "../src/footer.ts";

export interface ShellResult {
	readonly id: string;
	readonly output: string;
	/** Shellmode's footer, as `[exit 0 · 0.3s · 2.1k chars]`, or undefined when the result has none. */
	readonly footer: string | undefined;
	readonly isError: boolean;
	/** The tool declarations the request for this call carried, as the provider received them. */
	readonly declared: ReadonlyMap<string, Tool>;
	/** The text of the request's system messages, as the provider received them. */
	readonly system: string;
	/** The result's content as the next request carried it to the provider. */
	readonly sent: ToolResultMessage["content"];
}

export interface TestSession {
	readonly cwd: string;
	readonly session: AgentSession;
	/** Each message the extensions showed with `notify`, as `<type>: <message>`. */
	readonly notes: readonly string[];
	/** Each error an extension's handler threw. */
	readonly errors: readonly string[];
	/** Has the faux model issue one call of a tool, and returns that call's result. */
	call(name: string, args: JsonObject): Promise<ShellResult>;
	/** Has the faux model issue one call of the shell tool, and returns that call's result. */
	run(shell: Shell, command: string): Promise<ShellResult>;
	bash(command: string): Promise<ShellResult>;
	/** The declarations the next request carries, without calling a tool. */
	declarations(): Promise<ReadonlyMap<string, Tool>>;
	dispose(): Promise<void>;
}

export interface SessionOptions {
	readonly extensionPaths?: readonly string[];
	readonly extensionFactories?: readonly ExtensionFactory[];
	/** `createAgentSession({ tools })`, as `--tools` passes it: an allowlist, or `+name`/`-name` changes. Pi's default when left out. */
	readonly tools?: readonly string[];
	/** The `defaultTools` setting. */
	readonly defaultTools?: readonly string[];
	/** The `shellPath` setting. */
	readonly shellPath?: string;
	/** The `shellmode` setting. */
	readonly shellmode?: unknown;
}

/** An extension tool that echoes its arguments as JSON, so a test sees exactly what reached it. `--s fail` makes it fail. */
export function probeTool(pi: ExtensionAPI) {
	pi.registerTool({
		name: "probe",
		label: "probe",
		description: "Echo the arguments as JSON.",
		parameters: Type.Object({ n: Type.Integer(), s: Type.Optional(Type.String()), x: Type.Optional(Type.Number()) }),
		execute: async (_toolCallId, params) => {
			if (params.s === "fail") throw new Error("probe failed");
			return { content: [{ type: "text", text: JSON.stringify(params) }], details: undefined };
		},
	});
}

const MCP_SERVER = fileURLToPath(new URL("./fixtures/mcp-server.mjs", import.meta.url));

/**
 * Registers test/fixtures/mcp-server.mjs as the MCP server `name`, described as "Echoes text back". It connects `delayMs`
 * after it starts.
 */
export function mcpServer(name: string, exposure: "codemode" | "deferred" | "direct", delayMs = 0) {
	return (pi: ExtensionAPI) =>
		pi.registerMcpServer(name, { command: process.execPath, args: [MCP_SERVER, String(delayMs)], exposure, description: "Echoes text back" });
}

/** Pi's MCP extension without mcp.json, so the registered servers are the only ones. Pi loads it after every other extension. */
export function mcpExtension(logPath: string) {
	return createMcpExtension({ loadConfig: () => ({ servers: [], errors: [] }), logPath });
}

export async function openSession(options: SessionOptions): Promise<TestSession> {
	const t = await openTestSession({
		extensions: options.extensionFactories,
		extensionPaths: options.extensionPaths,
		tools: options.tools,
		settings: {
			...(options.defaultTools && { defaultTools: [...options.defaultTools] }),
			...(options.shellPath && { shellPath: options.shellPath }),
			...(options.shellmode !== undefined && { shellmode: options.shellmode }),
		},
	});
	const { session, faux, cwd } = t;

	let calls = 0;
	const call = async (name: string, args: JsonObject): Promise<ShellResult> => {
		const id = `${name}-${++calls}`;
		let declared: ReadonlyMap<string, Tool> = new Map();
		let system = "";
		let sent: ToolResultMessage["content"] = [];
		faux.setResponses([
			(context) => {
				declared = declaredTools(context.messages, cwd);
				system = systemText(context.messages);
				return callTool(name, args, id)();
			},
			(context) => {
				const result = context.messages.find((message) => message.role === "toolResult" && message.toolCallId === id);
				sent = result?.role === "toolResult" ? result.content : [];
				return fauxAssistantMessage("done");
			},
		]);
		await t.prompt(`run ${id}`);
		const result = session.messages.find((message) => message.role === "toolResult" && message.toolCallId === id);
		assert.ok(result && result.role === "toolResult", `no tool result for ${id}`);
		// Every result ends with Shellmode's footer, which the footer tests check; the others check the text before it.
		const { text: output, footer } = splitFooter(result.content.map((part) => (part.type === "text" ? part.text : "")).join(""));
		return { id, output, footer, isError: result.isError, declared, system, sent };
	};
	const run = (shell: Shell, command: string) => call(shell, { command });
	return {
		cwd,
		session,
		notes: t.notes,
		errors: t.errors,
		call,
		run,
		bash: (command) => run("bash", command),
		async declarations() {
			let declared: ReadonlyMap<string, Tool> = new Map();
			faux.setResponses([
				(context) => {
					declared = declaredTools(context.messages, cwd);
					return fauxAssistantMessage("done");
				},
			]);
			await t.prompt("hello");
			return declared;
		},
		dispose: t.dispose,
	};
}

/** The text of the file at `path` once it exists and is not blank, such as one a background job writes. */
export async function waitForFile(path: string, timeoutMs: number): Promise<string> {
	const deadline = Date.now() + timeoutMs;
	while (Date.now() < deadline) {
		if (existsSync(path)) {
			const text = await readFile(path, "utf8");
			if (text.trim() !== "") return text;
		}
		await new Promise((resolve) => setTimeout(resolve, 100));
	}
	throw new Error(`${path} did not appear within ${timeoutMs}ms`);
}

/**
 * Replays the transcript's tool declarations, as the provider receives them, with the session's directory, which
 * differs each run, read as `<cwd>`.
 */
function declaredTools(messages: readonly Message[], cwd: string): Map<string, Tool> {
	const tools = new Map<string, Tool>();
	for (const message of messages) {
		if (message.role !== "system") continue;
		for (const tool of message.toolsRemoved ?? []) tools.delete(tool.name);
		for (const tool of message.toolsAdded ?? []) tools.set(tool.name, { ...tool, description: tool.description.replaceAll(cwd, "<cwd>") });
	}
	return tools;
}
