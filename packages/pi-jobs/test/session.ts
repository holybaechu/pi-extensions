import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { type AssistantMessage, fauxAssistantMessage, fauxProvider, fauxToolCall, type Message } from "@earendil-works/pi-ai";
import {
	type AgentSession,
	createAgentSession,
	type CustomMessageEntry,
	DefaultResourceLoader,
	type ExtensionAPI,
	ModelRuntime,
	SessionManager,
	SettingsManager,
} from "@earendil-works/pi-coding-agent";
import jobs from "../src/index.ts";

// These tests may themselves run inside a child agent, which pi-jobs refuses to schedule in.
delete process.env.PI_SUBAGENT_PARENT_SESSION;

export type Reply = (messages: Message[]) => AssistantMessage | Promise<AssistantMessage>;

export interface ToolResult {
	text: string;
	isError: boolean;
	details: Record<string, unknown>;
}

export interface SessionOptions {
	mode?: "print" | "json" | "rpc";
	/** Skill files to load, by name, with their bodies. */
	skills?: Record<string, string>;
	/** Extensions loaded before pi-jobs. */
	before?: ((pi: ExtensionAPI) => void)[];
}

export interface TestSession {
	readonly session: AgentSession;
	readonly cwd: string;
	/** Every model request, as the conversation it sent. */
	readonly requests: Message[][];
	/** Run a prompt to the end with these replies. */
	prompt(text: string, ...replies: Reply[]): Promise<void>;
	/** Have the model call a tool in a turn of its own, and return the result. `then` replies to runs that start after it. */
	call(tool: string, args: Record<string, unknown>, ...then: Reply[]): Promise<ToolResult>;
	/** Queue replies for runs that a wake starts. */
	queue(...replies: Reply[]): void;
	/** The pi-jobs messages in the session. */
	messages(): string[];
	/** Wait until the condition holds, polling. */
	until(condition: () => boolean, what: string, timeoutMs?: number): Promise<void>;
	/** Wait until the session is idle with nothing queued. */
	idle(): Promise<void>;
	shutdown(): Promise<void>;
	dispose(): Promise<void>;
}

export const say = (text: string): Reply => () => fauxAssistantMessage(text);

export function callTool(tool: string, args: Record<string, unknown>): Reply {
	return () => fauxAssistantMessage([fauxToolCall(tool, args as Parameters<typeof fauxToolCall>[1], { id: `call-${tool}-${Math.random().toString(36).slice(2)}` })], { stopReason: "toolUse" });
}

/** A reply that takes this long, so the turn stays busy. */
export function slow(ms: number, reply: Reply): Reply {
	return async (messages) => {
		await new Promise((resolve) => setTimeout(resolve, ms));
		return reply(messages);
	};
}

export function sleep(ms: number): Promise<void> {
	return new Promise((resolve) => setTimeout(resolve, ms));
}

/** The text of a message, whatever its content shape. */
export function textOf(message: Message | undefined): string {
	if (!message) return "";
	if (typeof message.content === "string") return message.content;
	return message.content.flatMap((block) => (block.type === "text" ? [block.text] : [])).join("\n");
}

export async function openSession(options: SessionOptions = {}): Promise<TestSession> {
	const root = await mkdtemp(join(tmpdir(), "pi-jobs-test-"));
	const cwd = join(root, "work");
	const agentDir = join(root, "agent");
	await mkdir(cwd);
	await mkdir(agentDir);
	const skillPaths: string[] = [];
	for (const [name, body] of Object.entries(options.skills ?? {})) {
		const dir = join(root, "skills", name);
		await mkdir(dir, { recursive: true });
		await writeFile(join(dir, "SKILL.md"), `---\nname: ${name}\ndescription: A test skill named ${name}.\n---\n\n${body}\n`);
		skillPaths.push(dir);
	}

	const faux = fauxProvider();
	const modelRuntime = await ModelRuntime.create({ authPath: join(agentDir, "auth.json"), modelsPath: null, allowModelNetwork: false, refreshOnCreate: false });
	modelRuntime.registerNativeProvider(faux.provider);
	const requests: Message[][] = [];
	const record = (reply: Reply) => (context: { messages: Message[] }) => {
		const messages = context.messages.filter((message) => (message.role as string) !== "system");
		requests.push(messages);
		return reply(messages);
	};

	const settingsManager = SettingsManager.inMemory();
	const resourceLoader = new DefaultResourceLoader({
		cwd,
		agentDir,
		settingsManager,
		extensionFactories: [...(options.before ?? []), jobs],
		noSkills: true,
		additionalSkillPaths: skillPaths,
		noPromptTemplates: true,
		noThemes: true,
		noContextFiles: true,
	});
	await resourceLoader.reload();
	const { session } = await createAgentSession({ cwd, agentDir, modelRuntime, model: faux.getModel(), settingsManager, sessionManager: SessionManager.inMemory(), resourceLoader });
	const errors: string[] = [];
	await session.bindExtensions({ mode: options.mode ?? "rpc", onError: ({ error }) => errors.push(error) });
	let shutDown = false;

	const t: TestSession = {
		session,
		cwd,
		requests,
		async prompt(text, ...replies) {
			faux.appendResponses(replies.map(record));
			await session.prompt(text);
			if (errors.length > 0) throw new Error(`extension errors: ${errors.join("; ")}`);
		},
		async call(tool, args, ...then) {
			const before = session.state.messages.length;
			await t.prompt(`call ${tool}`, callTool(tool, args), say("ok"), ...then);
			const result = session.state.messages.slice(before).find((message) => message.role === "toolResult");
			if (result?.role !== "toolResult") throw new Error(`${tool} returned no result`);
			return { text: textOf(result), isError: result.isError, details: (result.details ?? {}) as Record<string, unknown> };
		},
		queue(...replies) {
			faux.appendResponses(replies.map(record));
		},
		messages() {
			return session.sessionManager
				.getBranch()
				.filter((entry): entry is CustomMessageEntry => entry.type === "custom_message" && entry.customType === "pi-jobs")
				.map((entry) => (typeof entry.content === "string" ? entry.content : ""));
		},
		async until(condition, what, timeoutMs = 10_000) {
			const deadline = Date.now() + timeoutMs;
			while (!condition()) {
				if (errors.length > 0) throw new Error(`extension errors: ${errors.join("; ")}`);
				if (Date.now() > deadline) throw new Error(`timed out waiting for ${what}`);
				await sleep(20);
			}
		},
		async idle() {
			await t.until(() => session.isIdle && faux.getPendingResponseCount() === 0, "the session to go idle");
		},
		async shutdown() {
			if (shutDown) return;
			shutDown = true;
			await session.extensionRunner.emit({ type: "session_shutdown", reason: "quit" });
		},
		async dispose() {
			await t.shutdown();
			session.dispose();
			await rm(root, { recursive: true, force: true, maxRetries: 5 });
		},
	};
	return t;
}
