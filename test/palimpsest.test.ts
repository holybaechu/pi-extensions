import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { dirname } from "node:path";
import { afterEach, beforeEach, test } from "node:test";
import { type AssistantMessage, fauxAssistantMessage, fauxThinking, fauxToolCall, type Message } from "@earendil-works/pi-ai";
import { type ContextEditEntry, convertToLlm, type SessionMessageEntry } from "@earendil-works/pi-coding-agent";
import { type FileLine, openSession, type Reply, type Request, type TestSession } from "./session.ts";

const PROMPT = `Your context is yours to manage. Before each request, Pi writes the messages you can edit to a JSON Lines file, one message per line. After each turn that runs tools, it adds a status line with your context size, the session's cost so far, and the file's path.

To remove a message, delete its line. To shorten or rewrite one, change its "content". Keep each "id" as it is. Your edit applies when the turn ends, and the next status line reports what changed. Thinking, images and tool calls can be removed but not rewritten, except a tool call's "arguments". Removing a tool call also removes its result. New lines are ignored.

Removing what you no longer need keeps you focused and makes each request cheaper. Inspect the file with a script rather than reading it whole, since reading it copies your context into a tool result. Each edit makes the next request reprocess your context from the first changed message, so fewer, larger edits cost less.`;

let t: TestSession;
beforeEach(async () => {
	t = await openSession();
});
afterEach(async () => {
	await t.dispose();
});

function echo(text: string, id: string, thinking?: string): Reply {
	return () => fauxAssistantMessage([...(thinking === undefined ? [] : [fauxThinking(thinking)]), fauxToolCall("echo", { text }, { id })], { stopReason: "toolUse" });
}

function say(text: string): Reply {
	return () => fauxAssistantMessage(text);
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
	return messages.flatMap((message) => (typeof message.content === "string" ? [message.content] : message.content.flatMap((block) => (block.type === "text" ? [block.text] : []))));
}

function toolResult(request: Request, toolCallId: string) {
	return request.messages.find((message) => message.role === "toolResult" && message.toolCallId === toolCallId);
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

	assert.deepEqual(toolResult(request, "call-1")?.content, [{ type: "text", text: "a" }]);
	assert.match(status, /^Applied your edit: rewrote 1 message, about 1 token fewer\.$/m);
});

test("removing an assistant message with a tool call removes its result too", async () => {
	await firstPrompt();
	const { request, status } = await afterEdit((lines) => lines.filter((line) => !(line.role === "assistant" && JSON.stringify(line.content).includes("call-1"))));

	assert.equal(toolResult(request, "call-1"), undefined);
	assert.deepEqual(orphans(request.messages), []);
	assert.match(status, /^Applied your edit: removed 2 messages, /m);
	assert.match(status, /^Removed 1 tool result with its call\.$/m);
});

test(`removing a tool result whose call stays leaves "[result removed]"`, async () => {
	await firstPrompt();
	const { request, status } = await afterEdit((lines) => lines.filter((line) => line.toolCallId !== "call-1"));

	assert.deepEqual(toolResult(request, "call-1")?.content, [{ type: "text", text: "[result removed]" }]);
	assert.deepEqual(orphans(request.messages), []);
	assert.match(status, /^Kept 1 tool call whose result you removed\. Its result is now "\[result removed\]"\.$/m);
});

test("a rewritten thinking block is refused, and its message stays unchanged", async () => {
	await firstPrompt("plan A");
	const id = entryId((entry) => entry.message.role === "assistant" && entry.message.content.some((block) => block.type === "thinking"));
	const { request, status, display } = await afterEdit((lines) =>
		lines.map((line) => (line.id === id && Array.isArray(line.content) ? { ...line, content: line.content.map((block) => (block.type === "thinking" ? { ...block, thinking: "plan B" } : block)) } : line)),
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
		lines.map((line) => (line.role === "assistant" && Array.isArray(line.content) ? { ...line, content: line.content.map((block) => (block.type === "toolCall" ? { ...block, arguments: { text: "x" } } : block)) } : line)),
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
	await t.prompt("second", editing((lines) => lines.filter((line) => !isOk(line)), echo("beta", "call-2")), () =>
		fauxAssistantMessage("", { stopReason: "error", errorMessage: failure }),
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
	await t.prompt("second", editing((lines) => lines.filter((line) => !isOk(line)), echo("beta", "call-2")), async () => {
		await t.session.extensionRunner.emit({ type: "after_provider_response", status: 503, headers: {} });
		return fauxAssistantMessage("", { stopReason: "error", errorMessage: "the provider failed" });
	});

	assert.equal(contextEdits().length, 1);
	const [request] = await t.prompt("third", say("done"));
	assert.ok(!texts(request?.messages ?? []).includes("ok"));
});

test("turns without an edit append no context_edit, and each request is what Pi built", async () => {
	const built =
		(reply: Reply): Reply =>
		(request) => {
			const expected = convertToLlm(t.session.sessionManager.buildSessionContext().messages).filter((message) => message.role !== "system");
			assert.deepEqual(request.messages, expected);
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
