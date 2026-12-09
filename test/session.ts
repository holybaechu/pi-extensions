import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { type AssistantMessage, fauxProvider, getSystemMessageText, type Message } from "@earendil-works/pi-ai";
import {
	type AgentSession,
	createAgentSession,
	type CustomMessageEntry,
	DefaultResourceLoader,
	type ExtensionAPI,
	ModelRuntime,
	type SessionEntry,
	SessionManager,
	SettingsManager,
} from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";
import palimpsest from "../src/index.ts";

export interface Request {
	readonly messages: Message[];
	readonly system: string;
}

export interface SessionOptions {
	/** Send requests through Pi's Anthropic provider with this key, to a stub of the API that gives the replies. */
	anthropicKey?: string;
	/** Extensions whose handlers run before Palimpsest's. */
	before?: ((pi: ExtensionAPI) => void)[];
}

/** A provider payload as Pi built it, and as the extensions after it left it. */
export interface Payload {
	readonly built: unknown;
	readonly sent: unknown;
}

export type Reply = (request: Request) => AssistantMessage | Promise<AssistantMessage>;

export interface FileLine {
	id: string;
	role: string;
	toolCallId?: string;
	content: unknown;
	[key: string]: unknown;
}

export interface TestSession {
	readonly session: AgentSession;
	prompt(text: string, ...replies: Reply[]): Promise<Request[]>;
	file(): string;
	readLines(): Promise<FileLine[]>;
	editLines(edit: (lines: FileLine[]) => (FileLine | string)[]): Promise<void>;
	entries(): SessionEntry[];
	statusMessages(): CustomMessageEntry[];
	payloads(): Payload[];
	dispose(): Promise<void>;
}

function echoTool(pi: ExtensionAPI) {
	pi.registerTool({
		name: "echo",
		label: "echo",
		description: "Return the text, repeated if asked.",
		parameters: Type.Object({ text: Type.String(), times: Type.Optional(Type.Integer({ minimum: 1 })) }),
		execute: async (_toolCallId, params) => ({ content: [{ type: "text", text: params.text.repeat(params.times ?? 1) }], details: undefined }),
	});
}

/** The stream the Messages API sends for this reply. */
function anthropicStream(message: AssistantMessage, model: string): Response {
	const blocks = message.content.flatMap((block, index): object[] => {
		const start = (content_block: object) => ({ type: "content_block_start", index, content_block });
		const delta = (delta: object) => ({ type: "content_block_delta", index, delta });
		const stop = { type: "content_block_stop", index };
		switch (block.type) {
			case "text":
				return [start({ type: "text", text: "" }), delta({ type: "text_delta", text: block.text }), stop];
			case "thinking":
				return [start({ type: "thinking", thinking: "", signature: "" }), delta({ type: "thinking_delta", thinking: block.thinking }), delta({ type: "signature_delta", signature: "signature" }), stop];
			case "toolCall":
				return [start({ type: "tool_use", id: block.id, name: block.name, input: {} }), delta({ type: "input_json_delta", partial_json: JSON.stringify(block.arguments) }), stop];
			default:
				return [];
		}
	});
	const usage = { input_tokens: 1, output_tokens: 1, cache_read_input_tokens: 0, cache_creation_input_tokens: 0 };
	// No message id, so Pi starts a new thread with each request and every body holds the whole conversation.
	const events = [
		{ type: "message_start", message: { type: "message", role: "assistant", model, content: [], stop_reason: null, usage } },
		...blocks,
		{ type: "message_delta", delta: { stop_reason: message.stopReason === "toolUse" ? "tool_use" : "end_turn", stop_sequence: null }, usage: { output_tokens: 1 } },
		{ type: "message_stop" },
	];
	const body = events.map((event) => `event: ${(event as { type: string }).type}\ndata: ${JSON.stringify(event)}\n\n`).join("");
	return new Response(body, { status: 200, headers: { "content-type": "text/event-stream" } });
}

export async function openSession(options: SessionOptions = {}): Promise<TestSession> {
	const root = await mkdtemp(join(tmpdir(), "palimpsest-test-"));
	const cwd = join(root, "work");
	const agentDir = join(root, "agent");
	await mkdir(cwd);
	await mkdir(agentDir);

	const { anthropicKey } = options;
	if (anthropicKey !== undefined) await writeFile(join(agentDir, "auth.json"), JSON.stringify({ anthropic: { type: "api_key", key: anthropicKey } }));
	const faux = fauxProvider();
	const modelRuntime = await ModelRuntime.create({ authPath: join(agentDir, "auth.json"), modelsPath: null, allowModelNetwork: false, refreshOnCreate: false });
	modelRuntime.registerNativeProvider(faux.provider);
	const model = anthropicKey === undefined ? faux.getModel() : modelRuntime.getModel("anthropic", "claude-sonnet-5-5");
	if (!model) throw new Error("Pi's catalog has no claude-sonnet-5-5");

	let replies: Reply[] = [];
	let requests: Request[] = [];
	const realFetch = globalThis.fetch;
	if (anthropicKey !== undefined) {
		globalThis.fetch = async () => {
			const reply = replies.shift();
			if (!reply) throw new Error("a request came with no reply left");
			const request = { messages: [], system: "" };
			requests.push(request);
			return anthropicStream(await reply(request), model.id);
		};
	}

	const payloads: Payload[] = [];
	let built: unknown;
	const recordBuilt = (pi: ExtensionAPI) => pi.on("before_provider_request", (event) => void (built = structuredClone(event.payload)));
	const recordSent = (pi: ExtensionAPI) => pi.on("before_provider_request", (event) => void payloads.push({ built, sent: structuredClone(event.payload) }));
	const settingsManager = SettingsManager.inMemory(anthropicKey === undefined ? undefined : { cacheWarming: "off" });
	const resourceLoader = new DefaultResourceLoader({
		cwd,
		agentDir,
		settingsManager,
		extensionFactories: [echoTool, ...(options.before ?? []), recordBuilt, palimpsest, recordSent],
		noSkills: true,
		noPromptTemplates: true,
		noThemes: true,
		noContextFiles: true,
	});
	await resourceLoader.reload();
	const { session } = await createAgentSession({ cwd, agentDir, modelRuntime, model, settingsManager, sessionManager: SessionManager.inMemory(), resourceLoader });
	const errors: string[] = [];
	await session.bindExtensions({ onError: ({ error }) => errors.push(error) });

	const statusMessages = () => session.sessionManager.getBranch().filter((entry): entry is CustomMessageEntry => entry.type === "custom_message" && entry.customType === "palimpsest");
	const file = () => {
		const named = statusMessages().map((entry) => (typeof entry.content === "string" ? / \| file (.+)$/m.exec(entry.content)?.[1] : undefined));
		const path = named.findLast((candidate) => candidate !== undefined);
		if (!path) throw new Error("no status line names the context file yet");
		return path;
	};
	const readLines = async () =>
		(await readFile(file(), "utf8"))
			.split("\n")
			.filter((line) => line !== "")
			.map((line) => JSON.parse(line) as FileLine);

	return {
		session,
		async prompt(text, ...given) {
			requests = [];
			replies = given;
			if (anthropicKey === undefined) {
				faux.setResponses(
					given.map((reply) => (context) => {
						const request = {
							messages: context.messages.filter((message): message is Message => message.role !== "system"),
							system: context.messages.flatMap((message) => (message.role === "system" ? [getSystemMessageText(message)] : [])).join("\n\n"),
						};
						requests.push(request);
						return reply(request);
					}),
				);
				replies = [];
			}
			await session.prompt(text);
			if (errors.length > 0) throw new Error(`extension errors: ${errors.join("; ")}`);
			const pending = faux.getPendingResponseCount() + replies.length;
			if (pending > 0) throw new Error(`${pending} replies were not used`);
			const last = session.state.messages.at(-1);
			if (anthropicKey !== undefined && last?.role === "assistant" && last.stopReason === "error") throw new Error(`the request failed: ${last.errorMessage}`);
			return requests;
		},
		file,
		readLines,
		async editLines(edit) {
			await writeFile(file(), edit(await readLines()).map((line) => `${typeof line === "string" ? line : JSON.stringify(line)}\n`).join(""));
		},
		entries: () => session.sessionManager.getBranch(),
		statusMessages,
		payloads: () => payloads,
		async dispose() {
			globalThis.fetch = realFetch;
			await session.extensionRunner.emit({ type: "session_shutdown", reason: "quit" });
			session.dispose();
			await rm(root, { recursive: true, force: true, maxRetries: 5 });
		},
	};
}
