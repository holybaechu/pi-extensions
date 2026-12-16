import assert from "node:assert/strict";
import { test } from "node:test";
import { fauxAssistantMessage, fauxText, fauxToolCall, type ImageContent, type Message, type TextContent } from "@earendil-works/pi-ai";
import { SessionManager } from "@earendil-works/pi-coding-agent";
import { diffEdit, type EditResult } from "../src/edit.ts";
import { snapshotOf } from "../src/lines.ts";

type Line = { id: string; role: string; content: unknown; [key: string]: unknown };

const user = (content: string): Message => ({ role: "user", content, timestamp: 0 });
const result = (toolCallId: string, content: (TextContent | ImageContent)[]): Message => ({
	role: "toolResult",
	toolCallId,
	toolName: "echo",
	content,
	isError: false,
	timestamp: 0,
});

function diff(messages: Message[], edit: (lines: Line[]) => string): { ids: string[]; result: EditResult } {
	const manager = SessionManager.inMemory();
	const ids = messages.map((message) => manager.appendMessage(message));
	const entries = manager.buildSessionProjection().entries;
	const snapshot = snapshotOf(entries);
	const lines = snapshot.text
		.trim()
		.split("\n")
		.map((line) => JSON.parse(line) as Line);
	return { ids, result: diffEdit(snapshot, edit(lines), entries) };
}

const jsonl = (lines: readonly (Line | string)[]) => lines.map((line) => (typeof line === "string" ? line : JSON.stringify(line))).join("\n");

function pythonDumps(value: unknown): string {
	const ascii = (text: string) => text.replace(/[^\x00-\x7f]/g, (char) => `\\u${char.charCodeAt(0).toString(16).padStart(4, "0")}`);
	if (Array.isArray(value)) return `[${value.map(pythonDumps).join(", ")}]`;
	if (typeof value === "object" && value !== null)
		return `{${Object.entries(value)
			.reverse()
			.map(([key, inner]) => `${ascii(JSON.stringify(key))}: ${pythonDumps(inner)}`)
			.join(", ")}}`;
	return ascii(JSON.stringify(value));
}

const greeting = () => [
	user("first"),
	fauxAssistantMessage([fauxText("café ☕"), fauxToolCall("echo", { text: "naïve" }, { id: "call-1" })], { stopReason: "toolUse" }),
	result("call-1", [fauxText("done")]),
];

test("lines that Python's json.dumps rewrote, with other spacing, escapes and key order, change nothing", () => {
	const signed = fauxAssistantMessage(
		[
			{ type: "thinking", thinking: "plan", thinkingSignature: "sig-1" },
			{ type: "text", text: "café ☕", textSignature: "sig-2" },
			fauxToolCall("echo", { text: "naïve" }, { id: "call-1" }),
		],
		{ stopReason: "toolUse" },
	);
	const { result: edit } = diff([user("first"), signed, result("call-1", [fauxText("done")])], (lines) => lines.map(pythonDumps).join("\n"));
	assert.deepEqual(edit.changes, []);
	assert.deepEqual(edit.report, ["Applied nothing: no message changed."]);
});

test(`removing the first message, a user message, empties it to "[removed]"`, () => {
	const { ids, result: edit } = diff([user("first"), fauxAssistantMessage("ok"), user("second")], (lines) =>
		jsonl(lines.filter((line) => line.role !== "user")),
	);
	assert.deepEqual(edit.changes, [
		{ type: "context_edit", targetId: ids[0], replacement: { content: "[removed]" } },
		{ type: "context_edit", targetId: ids[2], replacement: null },
	]);
	assert.ok(edit.report.includes(`Kept the first message as "[removed]", because some providers reject a context that starts with an assistant message.`));
});

test("an id on two lines applies nothing", () => {
	const { result: edit } = diff(greeting(), (lines) => jsonl([...lines, { ...(lines[0] as Line), content: "again" }]));
	assert.deepEqual(edit, { changes: [], inverse: [], report: ["Applied nothing: lines 1 and 4 have the same id."] });
});

test("a kept image keeps its data when the text beside it changes", () => {
	const image: ImageContent = { type: "image", mimeType: "image/png", data: Buffer.alloc(2048, 7).toString("base64") };
	const { ids, result: edit } = diff(
		[
			user("look"),
			fauxAssistantMessage(fauxToolCall("echo", { text: "shot" }, { id: "call-1" }), { stopReason: "toolUse" }),
			result("call-1", [fauxText("shot"), image]),
		],
		(lines) =>
			jsonl(
				lines.map((line) => {
					if (line.role !== "toolResult") return line;
					assert.deepEqual(line.content, [
						{ type: "text", text: "shot" },
						{ type: "image", mimeType: "image/png", data: "[image 1, 2 KB]" },
					]);
					return { ...line, content: [{ type: "text", text: "screenshot" }, (line.content as unknown[])[1]] };
				}),
			),
	);
	assert.deepEqual(edit.changes, [{ type: "context_edit", targetId: ids[2], replacement: { content: [{ type: "text", text: "screenshot" }, image] } }]);
});

test("empty content removes the message", () => {
	const { ids, result: edit } = diff([user("first"), fauxAssistantMessage("ok"), user("second"), fauxAssistantMessage("fine")], (lines) =>
		jsonl(lines.map((line, index) => (index === 1 ? { ...line, content: [] } : index === 2 ? { ...line, content: "" } : line))),
	);
	assert.deepEqual(edit.changes, [
		{ type: "context_edit", targetId: ids[1], replacement: null },
		{ type: "context_edit", targetId: ids[2], replacement: null },
	]);
});

test("a renamed tool call refuses its message, and the rest of the edit applies", () => {
	const { ids, result: edit } = diff([...greeting(), fauxAssistantMessage("ok")], (lines) =>
		jsonl(
			lines.flatMap((line) => {
				if (line.role === "assistant" && Array.isArray(line.content))
					return [{ ...line, content: line.content.map((block: { type: string }) => (block.type === "toolCall" ? { ...block, name: "other" } : block)) }];
				return line.content === "ok" ? [] : [line];
			}),
		),
	);
	assert.deepEqual(edit.changes, [{ type: "context_edit", targetId: ids[3], replacement: null }]);
	assert.ok(edit.report.includes(`Kept ${ids[1]} unchanged: a tool call can be removed but not rewritten, except its "arguments".`));
});

test("a block the role cannot hold refuses the message", () => {
	const { ids, result: edit } = diff(greeting(), (lines) =>
		jsonl(lines.map((line) => (line.role === "user" ? { ...line, content: [{ type: "thinking", thinking: "hm" }] } : line))),
	);
	assert.deepEqual(edit.changes, []);
	assert.ok(edit.report.includes(`Kept ${ids[0]} unchanged: a user message cannot hold a "thinking" block.`));
});

test("a string for an assistant message becomes one text block, and drops the tool call's result with the call", () => {
	const { ids, result: edit } = diff(greeting(), (lines) => jsonl(lines.map((line) => (line.role === "assistant" ? { ...line, content: "summary" } : line))));
	assert.deepEqual(edit.changes, [
		{ type: "context_edit", targetId: ids[1], replacement: { content: [{ type: "text", text: "summary" }] } },
		{ type: "context_edit", targetId: ids[2], replacement: null },
	]);
	const before =
		JSON.stringify([
			{ text: "café ☕", type: "text" },
			{ arguments: { text: "naïve" }, id: "call-1", name: "echo", type: "toolCall" },
		]).length + JSON.stringify("done").length;
	const saved = Math.round((before - JSON.stringify("summary").length) / 4);
	assert.deepEqual(edit.report.slice(0, 2), [
		`Applied your edit: removed 1 message and rewrote 1, about ${saved} tokens fewer.`,
		"Removed 1 tool result with its call.",
	]);
});

test("messages after the snapshot stay, and their results stay paired", () => {
	const manager = SessionManager.inMemory();
	const ids = greeting().map((message) => manager.appendMessage(message));
	const snapshot = snapshotOf(manager.buildSessionProjection().entries);
	ids.push(manager.appendMessage(fauxAssistantMessage(fauxToolCall("echo", { text: "later" }, { id: "call-2" }), { stopReason: "toolUse" })));
	ids.push(manager.appendMessage(result("call-2", [fauxText("later")])));

	const text = jsonl(
		snapshot.text
			.trim()
			.split("\n")
			.filter((line) => !line.includes("call-1")),
	);
	const edit = diffEdit(snapshot, text, manager.buildSessionProjection().entries);
	assert.deepEqual(
		edit.changes.map((change) => change.targetId),
		[ids[1], ids[2]],
	);
});

test("the inverse puts back each changed message's content", () => {
	const { ids, result: edit } = diff([user("first"), fauxAssistantMessage("ok")], (lines) => jsonl([lines[0] as Line]));
	assert.deepEqual(edit.inverse, [{ type: "context_edit", targetId: ids[1], replacement: { content: [{ type: "text", text: "ok" }] } }]);
});

test("a byte order mark before the first line, as Windows PowerShell 5.1 writes, is ignored", () => {
	const { ids, result: edit } = diff([user("first"), fauxAssistantMessage("ok")], (lines) => String.fromCharCode(0xfeff) + jsonl([lines[0] as Line]));
	assert.deepEqual(edit.changes, [{ type: "context_edit", targetId: ids[1], replacement: null }]);
});
