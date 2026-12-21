import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { dirname } from "node:path";
import { afterEach, beforeEach, test } from "node:test";
import { type AssistantMessage, fauxAssistantMessage, fauxThinking, fauxToolCall, type Message } from "@earendil-works/pi-ai";
import { type ContextEditEntry, convertToLlm, type ExtensionAPI, type SessionMessageEntry } from "@earendil-works/pi-coding-agent";
import { type FileLine, openSession, type Payload, type Reply, type Request, type SessionOptions, type TestSession } from "./session.ts";

const PROMPT = `Your context is yours to manage. Before each request, Pi writes the messages you can edit to a JSON Lines file, one message per line. After each turn that runs tools, it ends the last tool result with a status line giving your context size and the file's path. When a new request arrives, Pi lists your largest earlier messages after it.

To remove a message, delete its line. To shorten or rewrite one, change its "content". Keep each "id" as it is. Your edit applies when the turn ends, and the next status line reports what changed. Thinking, images and tool calls can be removed but not rewritten, except a tool call's "arguments". Removing a tool call also removes its result. New lines are ignored.

Removing what you no longer need keeps you focused. Inspect the file with a script rather than reading it whole, since reading it copies your context into a tool result. Each edit makes the next request reprocess your context from the first changed message, so make fewer, larger edits.`;

let t: TestSession;
beforeEach(async () => {
	t = await openSession();
});
afterEach(async () => {
	await t.dispose();
});

function echo(text: string, id: string, thinking?: string): Reply {
	return () =>
		fauxAssistantMessage([...(thinking === undefined ? [] : [fauxThinking(thinking)]), fauxToolCall("echo", { text }, { id })], { stopReason: "toolUse" });
}

function say(text: string): Reply {
	return () => fauxAssistantMessage(text);
}

/** A tool call whose result the context file sizes at this many tokens: its JSON string, quotes included, over 4. */
function large(tokens: number, id: string): Reply {
	return () => fauxAssistantMessage([fauxToolCall("echo", { text: "x", times: tokens * 4 - 2 }, { id })], { stopReason: "toolUse" });
}

function editing(edit: (lines: FileLine[]) => (FileLine | string)[], reply: Reply): Reply {
	return async (request) => {
		await t.editLines(edit);
		return reply(request);
	};
}

async function firstPrompt(thinking?: string) {
	await t.prompt("first", echo("alpha", "call-1", thinking), say("ok"));
}

async function afterEdit(edit: (lines: FileLine[]) => (FileLine | string)[]): Promise<{ request: Request; status: string; display: boolean }> {
	const requests = await t.prompt("second", editing(edit, echo("beta", "call-2")), say("done"));
	assert.equal(requests.length, 2);
	const status = t.statusMessages().at(-1);
	assert.equal(typeof status?.content, "string");
	return { request: requests[1] as Request, status: status?.content as string, display: status?.display === true };
}

function isOk(line: FileLine): boolean {
	return line.role === "assistant" && line.content === "ok";
}

function texts(messages: readonly Message[]): string[] {
	return messages.flatMap((message) =>
		typeof message.content === "string" ? [message.content] : message.content.flatMap((block) => (block.type === "text" ? [block.text] : [])),
	);
}

function toolResult(request: Request, toolCallId: string) {
	return request.messages.find((message) => message.role === "toolResult" && message.toolCallId === toolCallId);
}

/** The first prompt's status line, as the end of call-1's result carries it. */
function firstStatus() {
	return { type: "text", text: t.statusMessages()[0]?.content };
}

function orphans(messages: readonly Message[]): string[] {
	const calls = new Set<string>();
	const orphaned: string[] = [];
	for (const message of messages) {
		if (message.role === "assistant") for (const block of message.content) if (block.type === "toolCall") calls.add(block.id);
		if (message.role === "toolResult" && !calls.has(message.toolCallId)) orphaned.push(message.toolCallId);
	}
	return orphaned;
}

function contextEdits() {
	return t
		.entries()
		.filter((entry): entry is ContextEditEntry => entry.type === "context_edit")
		.map(({ targetId, replacement }) => ({ targetId, replacement }));
}

function entryId(predicate: (entry: SessionMessageEntry) => boolean): string {
	const entry = t.entries().find((candidate): candidate is SessionMessageEntry => candidate.type === "message" && predicate(candidate));
	assert.ok(entry);
	return entry.id;
}

const okId = () => entryId((entry) => entry.message.role === "assistant" && entry.message.stopReason === "stop");

const resultId = (toolCallId: string) => entryId((entry) => entry.message.role === "toolResult" && entry.message.toolCallId === toolCallId);

function notes() {
	return t.statusMessages().filter((entry) => typeof entry.content === "string" && entry.content.startsWith("[palimpsest] Your context file is "));
}

test("the request's system text carries the palimpsest section, with no path in it", async () => {
	const [request] = await t.prompt("hello", say("hi"));
	assert.ok(request?.system.includes(`<palimpsest>\n${PROMPT}\n</palimpsest>`));
});

test("after a turn, the file holds one line per editable message, keyed by its session entry", async () => {
	let editable: { id: string; role: string }[] = [];
	await t.prompt("first", echo("alpha", "call-1"), (request) => {
		editable = t.entries().flatMap((entry) => {
			if (entry.type === "custom_message") return [{ id: entry.id, role: "custom" }];
			if (entry.type === "message" && ["user", "assistant", "toolResult"].includes(entry.message.role)) return [{ id: entry.id, role: entry.message.role }];
			return [];
		});
		return say("ok")(request);
	});

	const lines = await t.readLines();
	assert.deepEqual(
		lines.map(({ id, role }) => ({ id, role })),
		editable,
	);
	assert.deepEqual(
		lines.map((line) => line.role),
		["user", "assistant", "toolResult", "custom"],
	);
	assert.deepEqual(lines[2], { id: lines[2]?.id, role: "toolResult", toolName: "echo", toolCallId: "call-1", content: "alpha" });
});

test("removing a line drops that message from the next request, and the session keeps the original", async () => {
	await firstPrompt();
	const ok = okId();
	const { request, status, display } = await afterEdit((lines) => lines.filter((line) => !isOk(line)));

	assert.ok(!texts(request.messages).includes("ok"));
	assert.ok(t.entries().some((entry) => entry.id === ok));
	assert.deepEqual(contextEdits(), [{ targetId: ok, replacement: null }]);
	assert.match(status, /^Applied your edit: removed 1 message, about 1 token fewer\.$/m);
	assert.equal(display, true);
});

test("rewriting a tool result changes what the next request carries", async () => {
	await firstPrompt();
	const { request, status } = await afterEdit((lines) => lines.map((line) => (line.toolCallId === "call-1" ? { ...line, content: "a" } : line)));

	assert.deepEqual(toolResult(request, "call-1")?.content, [{ type: "text", text: "a" }, firstStatus()]);
	assert.match(status, /^Applied your edit: rewrote 1 message, about 1 token fewer\.$/m);
});

test("removing an assistant message with a tool call removes its result too", async () => {
	await firstPrompt();
	const { request, status } = await afterEdit((lines) =>
		lines.filter((line) => !(line.role === "assistant" && JSON.stringify(line.content).includes("call-1"))),
	);

	assert.equal(toolResult(request, "call-1"), undefined);
	assert.deepEqual(orphans(request.messages), []);
	assert.match(status, /^Applied your edit: removed 2 messages, /m);
	assert.match(status, /^Removed 1 tool result with its call\.$/m);
});

test(`removing a tool result whose call stays leaves "[result removed]"`, async () => {
	await firstPrompt();
	const { request, status } = await afterEdit((lines) => lines.filter((line) => line.toolCallId !== "call-1"));

	assert.deepEqual(toolResult(request, "call-1")?.content, [{ type: "text", text: "[result removed]" }, firstStatus()]);
	assert.deepEqual(orphans(request.messages), []);
	assert.match(status, /^Kept 1 tool call whose result you removed\. Its result is now "\[result removed\]"\.$/m);
});

test("a rewritten thinking block is refused, and its message stays unchanged", async () => {
	await firstPrompt("plan A");
	const id = entryId((entry) => entry.message.role === "assistant" && entry.message.content.some((block) => block.type === "thinking"));
	const { request, status, display } = await afterEdit((lines) =>
		lines.map((line) =>
			line.id === id && Array.isArray(line.content)
				? { ...line, content: line.content.map((block) => (block.type === "thinking" ? { ...block, thinking: "plan B" } : block)) }
				: line,
		),
	);

	const assistant = request.messages.find((message): message is AssistantMessage => message.role === "assistant");
	assert.deepEqual(
		assistant?.content.flatMap((block) => (block.type === "thinking" ? [block.thinking] : [])),
		["plan A"],
	);
	assert.deepEqual(contextEdits(), []);
	assert.match(status, new RegExp(`^Kept ${id} unchanged: a thinking block can be removed but not rewritten\\.$`, "m"));
	assert.equal(display, true);
});

test("shortening a tool call's arguments keeps the call and its result", async () => {
	await t.prompt("first", echo("x".repeat(5000), "call-1"), say("ok"));
	const { request, status } = await afterEdit((lines) =>
		lines.map((line) =>
			line.role === "assistant" && Array.isArray(line.content)
				? { ...line, content: line.content.map((block) => (block.type === "toolCall" ? { ...block, arguments: { text: "x" } } : block)) }
				: line,
		),
	);

	const calls = request.messages.flatMap((message) => (message.role === "assistant" ? message.content : []));
	assert.deepEqual(
		calls.find((block) => block.type === "toolCall" && block.id === "call-1"),
		{ type: "toolCall", id: "call-1", name: "echo", arguments: { text: "x" } },
	);
	assert.ok(toolResult(request, "call-1"));
	assert.match(status, /^Applied your edit: rewrote 1 message, about 1,250 tokens fewer\.$/m);
});

test("a line that is not a JSON object applies nothing", async () => {
	await firstPrompt();
	let badLine = 0;
	const { request, status } = await afterEdit((lines) => {
		const kept = lines.filter((line) => !isOk(line));
		badLine = kept.length + 1;
		return [...kept, "not json"];
	});

	assert.ok(texts(request.messages).includes("ok"));
	assert.deepEqual(contextEdits(), []);
	assert.match(status, new RegExp(`^Applied nothing: line ${badLine} is not a JSON object\\.$`, "m"));
});

test("a line with an unknown id is ignored, and the rest of the edit applies", async () => {
	await firstPrompt();
	const { request, status } = await afterEdit((lines) => [...lines.filter((line) => !isOk(line)), { id: "nope", role: "user", content: "injected" }]);

	assert.ok(!texts(request.messages).includes("ok"));
	assert.ok(!texts(request.messages).includes("injected"));
	assert.match(status, /^Ignored 1 line with no known id\.$/m);
});

test("a request that fails after an edit undoes the edit, and the next prompt carries a note", async () => {
	await firstPrompt();
	const ok = okId();
	const failure = "400 messages.4: unexpected tool_use_id found in tool_result blocks";
	await t.prompt(
		"second",
		editing((lines) => lines.filter((line) => !isOk(line)), echo("beta", "call-2")),
		() => fauxAssistantMessage("", { stopReason: "error", errorMessage: failure }),
	);

	assert.deepEqual(contextEdits(), [
		{ targetId: ok, replacement: null },
		{ targetId: ok, replacement: { content: [{ type: "text", text: "ok" }] } },
	]);
	const last = t.session.state.messages.at(-1);
	assert.equal(last?.role === "assistant" && last.stopReason, "error");

	const [request] = await t.prompt("third", say("done"));
	assert.ok(texts(request?.messages ?? []).includes("ok"));
	const note = t.statusMessages().at(-1);
	assert.equal(note?.display, true);
	assert.match(note?.content as string, /^The request after your edit failed, so Palimpsest undid the edit\./m);
	assert.ok((note?.content as string).includes(failure));
	assert.ok(texts(request?.messages ?? []).includes(note?.content as string));
});

test("a request that fails with a transient status keeps the edit", async () => {
	await firstPrompt();
	await t.prompt(
		"second",
		editing((lines) => lines.filter((line) => !isOk(line)), echo("beta", "call-2")),
		async () => {
			await t.session.extensionRunner.emit({ type: "after_provider_response", status: 503, headers: {} });
			return fauxAssistantMessage("", { stopReason: "error", errorMessage: "the provider failed" });
		},
	);

	assert.equal(contextEdits().length, 1);
	const [request] = await t.prompt("third", say("done"));
	assert.ok(!texts(request?.messages ?? []).includes("ok"));
});

test("a status line reaches the model as the end of the tool result before it, with nothing after", async () => {
	const requests = await t.prompt("first", echo("alpha", "call-1"), say("ok"));
	const request = requests[1] as Request;
	const status = t.statusMessages()[0]?.content;

	assert.deepEqual(toolResult(request, "call-1")?.content, [
		{ type: "text", text: "alpha" },
		{ type: "text", text: status },
	]);
	assert.equal(request.messages.at(-1)?.role, "toolResult");
});

test("a new request after large tool results is followed by a note naming the three largest", async () => {
	await t.prompt("first", large(2000, "call-1"), large(3000, "call-2"), large(1000, "call-3"), large(1500, "call-4"), say("ok"));
	const file = t.file();
	const named = [resultId("call-2"), resultId("call-1"), resultId("call-4")];
	// The bench restarts Pi for each request, and shutdown removes the file. Pi writes it again before the first request.
	await t.session.extensionRunner.emit({ type: "session_shutdown", reason: "quit" });
	assert.ok(!existsSync(file));
	let ids: string[] = [];
	await t.prompt("second", async (request) => {
		ids = (await t.readLines()).map((line) => line.id);
		return say("done")(request);
	});

	assert.equal(notes().length, 1);
	const [note] = notes();
	const lines = String(note?.content).split("\n");
	// The rewrite counts the status lines, which hold the file's path, so its size varies with the temp directory.
	const cost = lines.splice(4, 1)[0];
	assert.match(
		cost ?? "",
		/^Removing them saves about 6,500 tokens on every later request\. The edit makes the next request write about [\d,]+ tokens to the cache again, which pays off after about \d+ requests?\.$/,
	);
	assert.deepEqual(lines, [
		`[palimpsest] Your context file is ${file}. These are its largest messages from before this request:`,
		`- ${named[0]}: echo result, about 3,000 tokens`,
		`- ${named[1]}: echo result, about 2,000 tokens`,
		`- ${named[2]}: echo result, about 1,500 tokens`,
		"Before you start, remove from the file what this request does not need. Keep whatever it does need.",
	]);
	assert.equal(note?.display, false);
	assert.ok([...named, note?.id].every((id) => id !== undefined && ids.includes(id)));
});

test("the note reaches the model as a user message of its own, after the prompt", async () => {
	await t.prompt("first", large(1500, "call-1"), say("ok"));
	const requests = await t.prompt("second", echo("beta", "call-2"), say("done"));
	const note = notes()[0]?.content;
	const status = t.statusMessages().at(-1)?.content;
	const shown = (request: Request) => request.messages.map((message) => ({ role: message.role, texts: texts([message]) }));

	assert.equal(typeof note, "string");
	assert.deepEqual(shown(requests[0] as Request).slice(-3), [
		{ role: "assistant", texts: ["ok"] },
		{ role: "user", texts: ["second"] },
		{ role: "user", texts: [note] },
	]);
	assert.deepEqual(shown(requests[1] as Request).slice(-4), [
		{ role: "user", texts: ["second"] },
		{ role: "user", texts: [note] },
		{ role: "assistant", texts: [] },
		{ role: "toolResult", texts: ["beta", status] },
	]);
});

test("the first request of a session gets no note, however large it is", async () => {
	const [request] = await t.prompt("x".repeat(8000), say("hi"));

	assert.deepEqual(
		request?.messages.map((message) => message.role),
		["user"],
	);
	assert.deepEqual(notes(), []);
});

test("a new request gets no note while every earlier message is under 1,000 tokens", async () => {
	await t.prompt("first", large(999, "call-1"), say("ok"));
	const [request] = await t.prompt("second", say("done"));

	assert.deepEqual(texts(request?.messages.slice(-2) ?? []), ["ok", "second"]);
	assert.deepEqual(notes(), []);
});

test("turns without an edit append no context_edit, and each request is what Pi built, its status lines aside", async () => {
	const isStatus = (text: string) => text.startsWith("[palimpsest]");
	const built =
		(reply: Reply): Reply =>
		(request) => {
			const messages = t.session.sessionManager
				.buildSessionContext()
				.messages.filter((message) => message.role !== "custom" || !isStatus(message.content as string));
			const expected = convertToLlm(messages).filter((message) => message.role !== "system");
			const sent = request.messages.map((message) =>
				message.role === "toolResult" ? { ...message, content: message.content.filter((block) => block.type !== "text" || !isStatus(block.text)) } : message,
			);
			assert.deepEqual(sent, expected);
			return reply(request);
		};
	await t.prompt("first", built(echo("alpha", "call-1")), built(say("ok")));
	await t.prompt("second", built(echo("beta", "call-2")), built(say("done")));

	assert.deepEqual(contextEdits(), []);
	assert.equal(t.statusMessages().length, 2);
	assert.ok(t.statusMessages().every((message) => message.display === false));
	assert.match(t.statusMessages()[0]?.content as string, /^\[palimpsest\] context [\d,]+ \/ [\d,]+ tokens \| file [^\\]+\/context\.jsonl$/);
});

test("a run's last message is its answer, as print mode reads it", async () => {
	await firstPrompt();
	await afterEdit((lines) => lines.filter((line) => !isOk(line)));

	const last = t.session.state.messages.at(-1);
	assert.equal(last?.role, "assistant");
	assert.deepEqual(last?.role === "assistant" && last.content, [{ type: "text", text: "done" }]);
});

test("session shutdown removes the session's directory", async () => {
	await firstPrompt();
	const dir = dirname(t.file());
	assert.ok(existsSync(dir));
	await t.session.extensionRunner.emit({ type: "session_shutdown", reason: "quit" });
	assert.ok(!existsSync(dir));
});

const API_KEY = "sk-ant-api03-test";
const SUBSCRIPTION_TOKEN = "sk-ant-oat01-test";

/** Replaces the session with one whose requests go through Pi's Anthropic provider. */
async function anthropic(key: string, before?: SessionOptions["before"]) {
	await t.dispose();
	t = await openSession({ anthropicKey: key, before });
}

interface Body {
	system?: { text?: string; cache_control?: unknown }[];
	tools?: { cache_control?: unknown }[];
	messages: { role: string; content: string | { type: string; tool_use_id?: string; cache_control?: unknown }[] }[];
}

/** Where a payload's cache breakpoints are, in prompt order: "tools[4]", "system[0]", or a message's block, "messages[3][0]". */
function breakpoints(payload: unknown): string[] {
	const body = payload as Body;
	return [
		...(body.tools ?? []).flatMap((tool, i) => (tool.cache_control ? [`tools[${i}]`] : [])),
		...(body.system ?? []).flatMap((block, i) => (block.cache_control ? [`system[${i}]`] : [])),
		...body.messages.flatMap((message, i) =>
			Array.isArray(message.content) ? message.content.flatMap((block, j) => (block.cache_control ? [`messages[${i}][${j}]`] : [])) : [],
		),
	];
}

/** The index of the message that holds this tool call's result. */
function resultIndex(payload: unknown, toolCallId: string): number {
	return (payload as Body).messages.findIndex((message) => Array.isArray(message.content) && message.content.some((block) => block.tool_use_id === toolCallId));
}

/** A payload as the cache reads it: without breakpoints, and with string content as the one text block it stands for. */
function cached(payload: unknown): Body {
	return JSON.parse(
		JSON.stringify(payload, (key, value: unknown) =>
			key === "cache_control" ? undefined : key === "content" && typeof value === "string" ? [{ type: "text", text: value }] : value,
		),
	);
}

/** A prompt with two tool calls, then one whose first turn rewrites call-2's result. Returns the index of the payload after the edit. */
async function editCall2(): Promise<number> {
	await t.prompt("first", echo("alpha", "call-1"), echo("gamma", "call-2"), say("ok"));
	const editTurn = t.payloads().length;
	await t.prompt(
		"second",
		editing((lines) => lines.map((line) => (line.toolCallId === "call-2" ? { ...line, content: "g" } : line)), echo("beta", "call-3")),
		say("done"),
	);
	assert.equal(contextEdits().length, 1);
	return editTurn + 1;
}

test("the request after an edit adds one breakpoint, where the last request before the edit put its own", async () => {
	await anthropic(API_KEY);
	const index = await editCall2();
	const { built, sent } = t.payloads()[index] as Payload;
	const target = resultIndex(sent, "call-1");
	assert.ok(target > 0 && target < resultIndex(sent, "call-2"));

	const kept = breakpoints(built);
	assert.equal(kept.length, 3);
	assert.deepEqual(breakpoints(sent), [...kept.slice(0, -1), `messages[${target}][0]`, ...kept.slice(-1)]);
	assert.deepEqual(cached(sent), cached(built));
	const added = ((sent as Body).messages[target]?.content as { cache_control?: unknown }[]).at(-1)?.cache_control;
	assert.deepEqual(added, (built as Body).system?.[0]?.cache_control);

	// The request that ended with call-1's result marked the same block, and sent the same prompt up to it.
	const writer = t.payloads().find((payload, i) => i < index && breakpoints(payload.sent).includes(`messages[${target}][0]`));
	assert.ok(writer);
	const prefix = (body: Body) => ({ tools: body.tools, system: body.system, messages: body.messages.slice(0, target + 1) });
	assert.deepEqual(prefix(cached(writer.sent)), prefix(cached(sent)));
});

test("requests that follow no edit go out as Pi built them, even when their earlier messages change", async () => {
	// From the third prompt on, call-2's result reads differently, changed by something other than an edit.
	let rewrite = false;
	const rewriteCall2 = (pi: ExtensionAPI) =>
		pi.on("before_provider_request", (event) => {
			for (const message of rewrite ? (event.payload as Body).messages : []) {
				for (const block of Array.isArray(message.content) ? message.content : [])
					if (block.tool_use_id === "call-2") Object.assign(block, { content: "rewritten" });
			}
		});
	await anthropic(API_KEY, [rewriteCall2]);
	const index = await editCall2();
	rewrite = true;
	await t.prompt("third", echo("delta", "call-4"), say("done"));

	assert.equal(t.payloads().length, 7);
	for (const [i, { built, sent }] of t.payloads().entries()) if (i !== index) assert.deepEqual(sent, built);
});

test("a request after an edit that already has four breakpoints gets no more", async () => {
	const markFirst = (pi: ExtensionAPI) =>
		pi.on("before_provider_request", (event) => {
			const first = (event.payload as Body).messages[0]?.content;
			const last = Array.isArray(first) ? first.at(-1) : undefined;
			if (last && !last.cache_control) last.cache_control = { type: "ephemeral" };
		});
	await anthropic(API_KEY, [markFirst]);
	const { built, sent } = t.payloads()[await editCall2()] as Payload;

	assert.equal(breakpoints(built).length, 4);
	assert.deepEqual(sent, built);
});

test("with a subscription token's four breakpoints, the one on Claude Code's identity line moves to before the edit", async () => {
	await anthropic(SUBSCRIPTION_TOKEN);
	const { built, sent } = t.payloads()[await editCall2()] as Payload;
	const target = resultIndex(sent, "call-1");

	assert.ok((built as Body).system?.[0]?.text?.startsWith("You are Claude Code"));
	assert.equal(breakpoints(built).length, 4);
	const kept = breakpoints(built).filter((at) => at !== "system[0]");
	assert.deepEqual(breakpoints(sent), [...kept.slice(0, -1), `messages[${target}][0]`, ...kept.slice(-1)]);
	assert.deepEqual(cached(sent), cached(built));
});

test("a payload with messages and system that is not an Anthropic Messages body is left alone, even after an edit", async () => {
	// Bedrock's Converse API sends messages and system too, and names the rest differently.
	const converse = (pi: ExtensionAPI) =>
		pi.on("before_provider_request", (event) => {
			const { model, max_tokens, ...rest } = event.payload as Record<string, unknown>;
			return { ...rest, modelId: model, inferenceConfig: { maxTokens: max_tokens } };
		});
	await anthropic(API_KEY, [converse]);
	await editCall2();

	assert.equal(t.payloads().length, 5);
	for (const { built, sent } of t.payloads()) assert.deepEqual(sent, built);
});
