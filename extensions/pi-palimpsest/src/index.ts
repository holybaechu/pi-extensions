import { mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import type { ContextEditEntryDraft, ContextEvent, ExtensionAPI, ExtensionContext, SessionBoundaryDraft, TurnEndEvent } from "@earendil-works/pi-coding-agent";
import { type AnthropicPayload, anthropicPayload, markBeforeEdit } from "./cache.ts";
import { count, diffEdit } from "./edit.ts";
import { canonical, type Snapshot, snapshotOf } from "./lines.ts";

export const PROMPT = `Your context is yours to manage. Before each request, Pi writes the messages you can edit to a JSON Lines file, one message per line. After each turn that runs tools, it ends the last tool result with a status line giving your context size and the file's path. When a new request arrives, Pi lists your largest earlier messages after it.

To remove a message, delete its line. To shorten or rewrite one, change its "content". Keep each "id" as it is. Your edit applies when the turn ends, and the next status line reports what changed. Thinking, images and tool calls can be removed but not rewritten, except a tool call's "arguments". Removing a tool call also removes its result. New lines are ignored.

Removing what you no longer need keeps you focused. Inspect the file with a script rather than reading it whole, since reading it copies your context into a tool result. Each edit makes the next request reprocess your context from the first changed message, so make fewer, larger edits.`;

function retryable(status: number): boolean {
	return status === 408 || status === 409 || status === 429 || status >= 500;
}

export default function palimpsest(pi: ExtensionAPI) {
	let snapshot: Snapshot | undefined;
	let inverse: ContextEditEntryDraft[] | undefined;
	let status: number | undefined;
	let previous: AnthropicPayload | undefined;
	let edited = false;

	pi.on("before_agent_start", (event, ctx) => {
		event.systemPromptOptions.sections.palimpsest = PROMPT;
		if (event.messageType !== "user") return;
		// Pi has not added the prompt yet, so the session holds only what came before it.
		const content = requestNote(contextFile(ctx), snapshotOf(ctx.sessionManager.buildSessionProjection().entries));
		return content === undefined ? undefined : { message: { customType: "palimpsest", content, display: false } };
	});

	pi.on("context", async (event, ctx) => {
		const file = contextFile(ctx);
		snapshot = snapshotOf(ctx.sessionManager.buildSessionProjection().entries);
		if ((await readText(file)) !== snapshot.text) {
			await mkdir(dirname(file), { recursive: true });
			await writeFile(file, snapshot.text);
		}
		return { messages: inToolResults(event.messages) };
	});

	pi.on("turn_start", () => {
		status = undefined;
	});

	pi.on("before_provider_request", (event) => {
		const payload = anthropicPayload(event.payload);
		const marked = edited && payload && previous ? markBeforeEdit(previous, payload) : undefined;
		edited = false;
		if (payload) previous = marked ?? payload;
		return marked;
	});

	pi.on("after_provider_response", (event) => {
		status = event.status;
	});

	pi.on("turn_end", async (event, ctx) => {
		const drafts: SessionBoundaryDraft[] = [];
		const report: string[] = [];
		if (inverse && event.outcome === "error" && (status === undefined || !retryable(status))) {
			drafts.push(...inverse);
			report.push(revertNote(event));
			inverse = undefined;
		} else if (event.outcome === "completed") {
			inverse = undefined;
		}

		const file = contextFile(ctx);
		const text = await readText(file);
		if (snapshot && text !== undefined && text !== snapshot.text) {
			const edit = diffEdit(snapshot, text, event.context.contextEntries);
			if (edit.changes.length > 0) inverse = edit.inverse;
			drafts.push(...edit.changes);
			report.push(...edit.report);
		}

		edited = drafts.length > 0;
		const content = [statusLine(ctx, file), ...report].join("\n");
		// A turn that ran tools is followed by another request. Any other turn ends the run, and print mode and other
		// readers of the session take its last message as the run's answer, so the report waits for the next prompt.
		if (event.outcome === "completed" && event.toolResults.length > 0) {
			return { entries: [...event.entries, ...drafts, { type: "custom_message", customType: "palimpsest", content, display: report.length > 0 }] };
		}
		if (report.length > 0) pi.sendMessage({ customType: "palimpsest", content, display: true }, { deliverAs: "nextTurn" });
		return drafts.length > 0 ? { entries: [...event.entries, ...drafts] } : undefined;
	});

	pi.on("session_shutdown", async (_event, ctx) => {
		await rm(dirname(contextFile(ctx)), { recursive: true, force: true, maxRetries: 5 });
	});
}

/** With forward slashes on Windows, which Git Bash, Python and Pi's own tools all accept. */
function contextFile(ctx: ExtensionContext): string {
	const file = join(tmpdir(), "pi-palimpsest", ctx.sessionManager.getSessionId(), "context.jsonl");
	return process.platform === "win32" ? file.replaceAll("\\", "/") : file;
}

async function readText(file: string): Promise<string | undefined> {
	try {
		return await readFile(file, "utf8");
	} catch {
		return undefined;
	}
}

function statusLine(ctx: ExtensionContext, file: string): string {
	const usage = ctx.getContextUsage();
	const tokens = usage?.tokens == null ? "unknown" : count(usage.tokens);
	const context = usage ? `context ${tokens} / ${count(usage.contextWindow)} tokens` : "context unknown";
	return `[palimpsest] ${context} | file ${file}`;
}

/**
 * A note to follow a new prompt. It reaches the model as user text, which it acts on, where it reads a tool result as data.
 * It names the largest messages before the prompt, sized as an edit's report sizes them, if any reaches 1,000 tokens.
 */
function requestNote(file: string, earlier: Snapshot): string | undefined {
	const largest = [...earlier.lines.values()]
		.map((line) => ({ line, tokens: Math.round(canonical(line.content).length / 4) }))
		.filter(({ tokens }) => tokens >= 1000)
		.sort((a, b) => b.tokens - a.tokens)
		.slice(0, 3);
	if (largest.length === 0) return undefined;
	return [
		`[palimpsest] Your context file is ${file}. These are its largest messages from before this request:`,
		...largest.map(
			({ line, tokens }) => `- ${line.id}: ${line.role === "toolResult" ? `${line.toolName} result` : `${line.role} message`}, about ${count(tokens)} tokens`,
		),
		"Before you start, remove from the file what this request does not need. Keep whatever it does need.",
	].join("\n");
}

/**
 * The session keeps each status line as a message of its own. Sent that way, it is user text after every tool result,
 * and the model learns to end its turn there, so requests carry it as the end of the tool result before it instead.
 */
function inToolResults(messages: ContextEvent["messages"]): ContextEvent["messages"] {
	const sent: ContextEvent["messages"] = [];
	for (const message of messages) {
		const previous = sent.at(-1);
		if (message.role === "custom" && message.customType === "palimpsest" && previous?.role === "toolResult") {
			const status = typeof message.content === "string" ? [{ type: "text" as const, text: message.content }] : message.content;
			sent[sent.length - 1] = { ...previous, content: [...previous.content, ...status] };
		} else {
			sent.push(message);
		}
	}
	return sent;
}

function revertNote(event: TurnEndEvent): string {
	const error = (event.message.role === "assistant" && event.message.errorMessage) || "no error message";
	const quoted = error.length > 300 ? `${error.slice(0, 300)}...` : error;
	return `The request after your edit failed, so Palimpsest undid the edit. The error was "${quoted}".`;
}
