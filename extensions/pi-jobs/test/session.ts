import type { AssistantMessage, Message } from "@earendil-works/pi-ai";
import type { AgentSession, CustomMessageEntry, ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { callTool, conversation, openSession as openTestSession, say, sleep, textOf } from "@holybaechu/pi-test";
import jobs from "../src/index.ts";

export { callTool, say, sleep, textOf };

// These tests may themselves run inside a child agent, which pi-jobs refuses to schedule in.
delete process.env.PI_SUBAGENT_CHILD;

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
	/** Pi's settings, as settings.json holds them. */
	settings?: Record<string, unknown>;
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

/** A reply that takes this long, so the turn stays busy. */
export function slow(ms: number, reply: Reply): Reply {
	return async (messages) => {
		await new Promise((resolve) => setTimeout(resolve, ms));
		return reply(messages);
	};
}

export async function openSession(options: SessionOptions = {}): Promise<TestSession> {
	const t = await openTestSession({
		mode: options.mode ?? "rpc",
		skills: options.skills,
		settings: options.settings,
		extensions: [...(options.before ?? []), jobs],
	});
	const { session, faux } = t;
	const requests: Message[][] = [];
	const record = (reply: Reply) => (context: { messages: Message[] }) => {
		const messages = conversation(context.messages);
		requests.push(messages);
		return reply(messages);
	};

	const s: TestSession = {
		session,
		cwd: t.cwd,
		requests,
		async prompt(text, ...replies) {
			faux.appendResponses(replies.map(record));
			await t.prompt(text);
		},
		async call(tool, args, ...then) {
			const before = session.state.messages.length;
			await s.prompt(`call ${tool}`, callTool(tool, args), say("ok"), ...then);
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
		until: t.until,
		async idle() {
			await t.until(() => session.isIdle && faux.getPendingResponseCount() === 0, "the session to go idle");
		},
		shutdown: t.shutdown,
		dispose: t.dispose,
	};
	return s;
}
