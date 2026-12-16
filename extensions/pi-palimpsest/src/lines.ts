import type { ImageContent, JsonObject, TextContent, ThinkingContent, ToolCall } from "@earendil-works/pi-ai";
import type { ContextEditableContent, ProjectedSessionEntry, SessionEntry } from "@earendil-works/pi-coding-agent";

export type Role = "user" | "assistant" | "toolResult" | "custom";

export type Block = TextContent | ImageContent | ThinkingContent | ToolCall;

export type BlockView =
	| { type: "text"; text: string }
	| { type: "thinking"; thinking: string }
	| { type: "image"; mimeType: string; data: string }
	| { type: "toolCall"; id: string; name: string; arguments: JsonObject };

export interface Line {
	id: string;
	role: Role;
	toolName?: string;
	toolCallId?: string;
	isError?: true;
	customType?: string;
	content: string | BlockView[];
}

export interface Snapshot {
	text: string;
	lines: Map<string, Line>;
}

export interface Source {
	line: Omit<Line, "content">;
	raw: ContextEditableContent;
}

/** Pi accepts a `context_edit` of no other entry. */
export function sourceOf(entry: SessionEntry): Source | undefined {
	if (entry.type === "custom_message") return { line: { id: entry.id, role: "custom", customType: entry.customType }, raw: entry.content ?? [] };
	if (entry.type !== "message") return undefined;
	const { id } = entry;
	const message = entry.message;
	switch (message.role) {
		case "user":
		case "assistant":
			return { line: { id, role: message.role }, raw: message.content ?? [] };
		case "toolResult":
			return {
				line: { id, role: "toolResult", toolName: message.toolName, toolCallId: message.toolCallId, ...(message.isError && { isError: true }) },
				raw: message.content ?? [],
			};
		default:
			return undefined;
	}
}

export function projectedContent(projected: ProjectedSessionEntry): ContextEditableContent | undefined {
	const message = projected.messages[0];
	if (!message) return undefined;
	switch (message.role) {
		case "user":
		case "assistant":
		case "toolResult":
		case "custom":
			return message.content;
		default:
			return undefined;
	}
}

export function snapshotOf(entries: readonly ProjectedSessionEntry[]): Snapshot {
	const lines = entries.flatMap((projected) => {
		const source = sourceOf(projected.sourceEntry);
		const content = projectedContent(projected);
		return source && content !== undefined ? [{ ...source.line, content: view(content, source.raw) }] : [];
	});
	return { text: lines.map((line) => `${JSON.stringify(line)}\n`).join(""), lines: new Map(lines.map((line) => [line.id, line])) };
}

export function view(content: ContextEditableContent, raw: ContextEditableContent): string | BlockView[] {
	if (typeof content === "string") return content;
	const images = rawImages(raw);
	const views = blocksOf(content).map((block) => viewBlock(block, images));
	return views.length === 1 && views[0]?.type === "text" ? views[0].text : views;
}

function viewBlock(block: Block, rawImages: readonly ImageContent[]): BlockView {
	switch (block.type) {
		case "text":
			return { type: "text", text: block.text };
		case "thinking":
			return { type: "thinking", thinking: block.thinking };
		case "toolCall":
			return { type: "toolCall", id: block.id, name: block.name, arguments: block.arguments };
		case "image": {
			const number = rawImages.findIndex((image) => image.data === block.data) + 1 || rawImages.length + 1;
			const kb = Math.max(1, Math.round(Buffer.byteLength(block.data, "base64") / 1024));
			return { type: "image", mimeType: block.mimeType, data: `[image ${number}, ${kb} KB]` };
		}
	}
}

function rawImages(raw: ContextEditableContent): ImageContent[] {
	return blocksOf(raw).filter((block): block is ImageContent => block.type === "image");
}

export function blocksOf(content: ContextEditableContent): readonly Block[] {
	return typeof content === "string" ? [{ type: "text", text: content }] : content;
}

const ALLOWED: Record<Role, readonly string[]> = {
	user: ["text", "image"],
	custom: ["text", "image"],
	toolResult: ["text", "image"],
	assistant: ["text", "thinking", "toolCall"],
};

const ROLE_NAMES: Record<Role, string> = {
	user: "a user message",
	custom: "a custom message",
	toolResult: "a tool result",
	assistant: "an assistant message",
};

export type Restored = { content: ContextEditableContent | null } | { refused: string };

export function restore(role: Role, edited: unknown, raw: ContextEditableContent): Restored {
	if (typeof edited === "string" && (role === "user" || role === "custom")) return { content: edited === "" ? null : edited };
	const blocks: unknown = typeof edited === "string" ? [{ type: "text", text: edited }] : edited;
	if (!Array.isArray(blocks)) return { refused: `"content" must be a string or a list of blocks` };
	const images = rawImages(raw);
	const candidates: Candidate[] = blocksOf(raw).map((block) => ({ block, view: canonical(viewBlock(block, images)), used: false }));
	const restored: Block[] = [];
	for (const [index, block] of blocks.entries()) {
		const key = canonical(block);
		const match = candidates.find((candidate) => !candidate.used && candidate.view === key);
		const rebuilt = match ? { block: match.block } : rebuild(role, block, index, candidates);
		if ("refused" in rebuilt) return rebuilt;
		if (match) match.used = true;
		restored.push(rebuilt.block);
	}
	const kept = restored.filter((block) => block.type !== "text" || block.text !== "");
	return { content: kept.length === 0 ? null : (kept as ContextEditableContent) };
}

interface Candidate {
	readonly block: Block;
	readonly view: string;
	used: boolean;
}

function rebuild(role: Role, block: unknown, index: number, candidates: readonly Candidate[]): { block: Block } | { refused: string } {
	if (!isJsonObject(block) || typeof block.type !== "string") return { refused: `block ${index + 1} has no "type"` };
	if (!ALLOWED[role].includes(block.type)) return { refused: `${ROLE_NAMES[role]} cannot hold a ${JSON.stringify(block.type)} block` };
	switch (block.type) {
		case "text":
			return typeof block.text === "string" ? { block: { type: "text", text: block.text } } : { refused: `block ${index + 1} needs a string "text"` };
		case "toolCall": {
			const call = candidates.find(({ block: raw, used }) => !used && raw.type === "toolCall" && raw.id === block.id && raw.name === block.name);
			if (!call || call.block.type !== "toolCall") return { refused: `a tool call can be removed but not rewritten, except its "arguments"` };
			if (!isJsonObject(block.arguments)) return { refused: `a tool call's "arguments" must be a JSON object` };
			call.used = true;
			return { block: { ...call.block, arguments: block.arguments } };
		}
		case "thinking":
			return { refused: "a thinking block can be removed but not rewritten" };
		default:
			return { refused: "an image can be removed but not rewritten" };
	}
}

export function canonical(value: unknown): string {
	return JSON.stringify(value, (_key, inner: unknown) =>
		isJsonObject(inner) ? Object.fromEntries(Object.entries(inner).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))) : inner,
	);
}

export function isJsonObject(value: unknown): value is JsonObject {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}
