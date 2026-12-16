import type { JsonObject } from "@earendil-works/pi-ai";
import type { ContextEditableContent, ContextEditEntryDraft, ProjectedSessionEntry } from "@earendil-works/pi-coding-agent";
import { blocksOf, canonical, isJsonObject, projectedContent, restore, type Snapshot, type Source, sourceOf, view } from "./lines.ts";

export interface EditResult {
	changes: ContextEditEntryDraft[];
	inverse: ContextEditEntryDraft[];
	report: string[];
}

interface Slot {
	readonly source: Source;
	readonly before: ContextEditableContent;
	after: ContextEditableContent | null;
}

const RESULT_REMOVED: ContextEditableContent = [{ type: "text", text: "[result removed]" }];

export function diffEdit(snapshot: Snapshot, text: string, entries: readonly ProjectedSessionEntry[]): EditResult {
	const parsed = parseLines(text);
	if ("error" in parsed) return { changes: [], inverse: [], report: [`Applied nothing: ${parsed.error}.`] };
	const edited = new Map(parsed.flatMap((line) => (typeof line.id === "string" && snapshot.lines.has(line.id) ? [[line.id, line] as const] : [])));
	const unknown = parsed.length - edited.size;

	const slots = entries.flatMap((projected): Slot[] => {
		const source = sourceOf(projected.sourceEntry);
		const content = projectedContent(projected);
		return source && content !== undefined ? [{ source, before: content, after: content }] : [];
	});

	const refusals: string[] = [];
	for (const slot of slots) {
		const { id, role } = slot.source.line;
		const shown = snapshot.lines.get(id);
		if (!shown) continue;
		const line = edited.get(id);
		if (!line) {
			slot.after = null;
			continue;
		}
		if (canonical(line.content) === canonical(shown.content)) continue;
		const restored = restore(role, line.content, slot.source.raw);
		if ("refused" in restored) refusals.push(`Kept ${id} unchanged: ${restored.refused}.`);
		else slot.after = restored.content;
	}

	const calls = new Set(
		slots.flatMap(({ source, after }) =>
			source.line.role === "assistant" && after !== null ? blocksOf(after).flatMap((block) => (block.type === "toolCall" ? [block.id] : [])) : [],
		),
	);
	let orphaned = 0;
	let emptied = 0;
	for (const slot of slots) {
		const { role, toolCallId } = slot.source.line;
		if (role !== "toolResult" || toolCallId === undefined) continue;
		if (!calls.has(toolCallId) && slot.after !== null) {
			slot.after = null;
			orphaned++;
		} else if (calls.has(toolCallId) && slot.after === null) {
			slot.after = RESULT_REMOVED;
			emptied++;
		}
	}

	// Some providers reject a context that starts with an assistant message.
	const firstId = entries.find((projected) => projected.messages.some((message) => message.role !== "system"))?.sourceEntry.id;
	const first = slots.find((slot) => slot.source.line.id === firstId);
	const guarded = first !== undefined && first.after === null && (first.source.line.role === "user" || first.source.line.role === "custom");
	if (guarded) first.after = "[removed]";

	const changed = slots.filter((slot) => slot.after === null || canonical(blocksOf(slot.after)) !== canonical(blocksOf(slot.before)));
	const changes = changed.map(
		({ source, after }): ContextEditEntryDraft => ({ type: "context_edit", targetId: source.line.id, replacement: after === null ? null : { content: after } }),
	);
	const inverse = changed.map(
		({ source, before }): ContextEditEntryDraft => ({ type: "context_edit", targetId: source.line.id, replacement: { content: before } }),
	);
	const removed = changes.filter((change) => change.replacement === null).length;
	const saved = Math.round(
		changed.reduce((sum, { source, before, after }) => sum + shownSize(before, source) - (after === null ? 0 : shownSize(after, source)), 0) / 4,
	);

	return {
		changes,
		inverse,
		report: [
			changes.length === 0
				? "Applied nothing: no message changed."
				: `Applied your edit: ${summary(removed, changes.length - removed)}, about ${count(Math.abs(saved))} ${plural(Math.abs(saved), "token", "tokens")} ${saved >= 0 ? "fewer" : "more"}.`,
			...(orphaned > 0
				? [`Removed ${count(orphaned)} ${plural(orphaned, "tool result", "tool results")} with ${plural(orphaned, "its call", "their calls")}.`]
				: []),
			...(emptied > 0
				? [
						`Kept ${count(emptied)} ${plural(emptied, "tool call whose result", "tool calls whose results")} you removed. ${plural(emptied, "Its result is", "Their results are")} now "[result removed]".`,
					]
				: []),
			...(guarded ? [`Kept the first message as "[removed]", because some providers reject a context that starts with an assistant message.`] : []),
			...(unknown > 0 ? [`Ignored ${count(unknown)} ${plural(unknown, "line", "lines")} with no known id.`] : []),
			...refusals,
		],
	};
}

function parseLines(text: string): JsonObject[] | { error: string } {
	const lines: JsonObject[] = [];
	const seen = new Map<string, number>();
	for (const [index, raw] of text
		.replace(/^\uFEFF/, "")
		.split(/\r?\n/)
		.entries()) {
		if (raw.trim() === "") continue;
		let line: unknown;
		try {
			line = JSON.parse(raw);
		} catch {
			line = undefined;
		}
		if (!isJsonObject(line)) return { error: `line ${index + 1} is not a JSON object` };
		if (typeof line.id === "string") {
			const previous = seen.get(line.id);
			if (previous !== undefined) return { error: `lines ${previous} and ${index + 1} have the same id` };
			seen.set(line.id, index + 1);
		}
		lines.push(line);
	}
	return lines;
}

function shownSize(content: ContextEditableContent, source: Source): number {
	return canonical(view(content, source.raw)).length;
}

function summary(removed: number, rewrote: number): string {
	if (rewrote === 0) return `removed ${count(removed)} ${plural(removed, "message", "messages")}`;
	if (removed === 0) return `rewrote ${count(rewrote)} ${plural(rewrote, "message", "messages")}`;
	return `removed ${count(removed)} ${plural(removed, "message", "messages")} and rewrote ${count(rewrote)}`;
}

function plural(n: number, one: string, many: string): string {
	return n === 1 ? one : many;
}

export function count(n: number): string {
	return n.toLocaleString("en-US");
}
