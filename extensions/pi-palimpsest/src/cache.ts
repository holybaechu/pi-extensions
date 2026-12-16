import type { JsonObject } from "@earendil-works/pi-ai";
import { isJsonObject } from "./lines.ts";

interface Message extends JsonObject {
	role: string;
	content: string | JsonObject[];
}

/** An Anthropic Messages request body, as Pi's provider builds it. */
export interface AnthropicPayload extends JsonObject {
	messages: Message[];
	system: JsonObject[];
}

/** The API rejects a request with more cache breakpoints than this. */
const BREAKPOINTS = 4;

/** The blocks Pi puts its breakpoint on when they end a request's last message. */
const MARKABLE = ["text", "image", "tool_result"];

export function anthropicPayload(payload: unknown): AnthropicPayload | undefined {
	if (!isJsonObject(payload) || typeof payload.model !== "string" || typeof payload.max_tokens !== "number") return undefined;
	const { messages, system } = payload;
	const shaped = Array.isArray(system) && system.every(isJsonObject) && Array.isArray(messages) && messages.every(isMessage);
	return shaped ? (payload as AnthropicPayload) : undefined;
}

/**
 * Pi marks each request's last block as a cache breakpoint, and the entry written there is read back only from a
 * breakpoint at most 20 blocks later. After an edit, the next request differs from the first changed message on,
 * usually more than 20 blocks before its end, so its one moving breakpoint finds nothing and the whole prompt after
 * the system prompt is written again. This adds a breakpoint where the last earlier request before the change ended,
 * so the request reads the entry written there instead. It returns undefined when it adds none.
 */
export function markBeforeEdit(previous: AnthropicPayload, payload: AnthropicPayload): AnthropicPayload | undefined {
	const changed = firstChange(previous.messages, payload.messages);
	if (changed === previous.messages.length) return undefined;
	const index = lastRequestEnd(payload.messages, changed);
	const message = payload.messages[index];
	if (message === undefined) return undefined;
	const blocks = typeof message.content === "string" ? [{ type: "text", text: message.content }] : message.content;
	const last = blocks.at(-1);
	if (last === undefined || "cache_control" in last) return undefined;

	const later = markers(payload.messages.slice(index + 1));
	const earlier = [...markers(payload.tools), ...markers(payload.system), ...markers(payload.messages.slice(0, index + 1))];
	// Copied from the next breakpoint, as the API rejects a longer lifetime after a shorter one.
	const control = (later[0] ?? earlier.at(-1))?.cache_control;
	// With a subscription token, Pi marks Claude Code's one-line identity and then the system prompt. The identity's
	// entry holds one line more than the tools' own, so its breakpoint is the one to spare when all four are taken.
	const system = payload.system.filter((block) => "cache_control" in block);
	const spare = earlier.length + later.length >= BREAKPOINTS && system.length > 1 ? system[0] : undefined;
	if (control === undefined || earlier.length + later.length - (spare ? 1 : 0) >= BREAKPOINTS) return undefined;

	return {
		...payload,
		system: payload.system.map((block) => (block === spare ? withoutMarker(block) : block)),
		messages: payload.messages.with(index, { ...message, content: [...blocks.slice(0, -1), { ...last, cache_control: control }] }),
	};
}

function isMessage(value: unknown): value is Message {
	return (
		isJsonObject(value) &&
		typeof value.role === "string" &&
		(typeof value.content === "string" || (Array.isArray(value.content) && value.content.every(isJsonObject)))
	);
}

/** The index of the first message that differs to the cache, or the shorter list's length if none does. */
function firstChange(before: readonly Message[], after: readonly Message[]): number {
	const index = before.findIndex((message, i) => i >= after.length || cached(message) !== cached(after[i]));
	return index === -1 ? before.length : index;
}

/** A message as the cache reads it: markers aside, and string content as the one text block it stands for. */
function cached(message: Message | undefined): string {
	return JSON.stringify(message, (key, value: unknown) =>
		key === "cache_control" ? undefined : key === "content" && typeof value === "string" ? [{ type: "text", text: value }] : value,
	);
}

/**
 * The index of the last message before `end` that ended an earlier request, or -1: a user message ending in a block
 * Pi marks, answered by the next message. Messages with no content are the effort settings Pi puts before answers.
 */
function lastRequestEnd(messages: readonly Message[], end: number): number {
	let next = messages.slice(end).find((message) => message.content.length > 0)?.role;
	for (let index = end - 1; index >= 0; index--) {
		const message = messages[index];
		if (message === undefined || message.content.length === 0) continue;
		const last = typeof message.content === "string" ? "text" : message.content.at(-1)?.type;
		if (next === "assistant" && message.role === "user" && typeof last === "string" && MARKABLE.includes(last)) return index;
		next = message.role;
	}
	return -1;
}

/** Every block that carries a breakpoint, in the order the API reads them, tool results' own content included. */
function markers(value: unknown): JsonObject[] {
	if (!Array.isArray(value)) return [];
	return value.filter(isJsonObject).flatMap((item) => [...markers(item.content), ...("cache_control" in item ? [item] : [])]);
}

function withoutMarker(block: JsonObject): JsonObject {
	const { cache_control: _, ...rest } = block;
	return rest;
}
