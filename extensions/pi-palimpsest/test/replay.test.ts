import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { replay, report } from "../bench/replay.ts";

const T0 = Date.parse("2026-12-20T12:00:00Z");
let last: string | null = null;
let n = 0;

function entry(fields: Record<string, unknown>, minute: number) {
	const id = `e${++n}`;
	const made = { id, parentId: last, timestamp: new Date(T0 + minute * 60_000).toISOString(), ...fields };
	last = id;
	return made;
}

/** Billed as Opus 5.5 is: $0.20 per million tokens read from the cache and $5.00 written. */
function assistant(minute: number, read: number, write: number, content: unknown[] = [{ type: "text", text: "ok" }]) {
	const usage = {
		input: 2,
		output: 10,
		cacheRead: read,
		cacheWrite: write,
		cost: { input: 0, output: 0, cacheRead: read * 2e-7, cacheWrite: write * 5e-6, total: 0 },
	};
	return entry({ type: "message", message: { role: "assistant", content, usage, timestamp: T0 + minute * 60_000 } }, minute);
}

const user = (minute: number, text: string) => entry({ type: "message", message: { role: "user", content: text, timestamp: T0 + minute * 60_000 } }, minute);

test("an edit after the note is priced by what it saved in reads and what the next request wrote again", () => {
	n = 0;
	last = null;
	const big = "x".repeat(40_000);
	const entries = [
		user(0, "first"),
		assistant(0, 5000, 2000, [{ type: "toolCall", id: "c1", name: "read", arguments: { path: "f" } }]),
		entry({ type: "message", message: { role: "toolResult", toolCallId: "c1", toolName: "read", content: [{ type: "text", text: big }], isError: false } }, 0),
		assistant(0, 7000, 10_000),
		user(60, "second"),
		entry({ type: "custom_message", customType: "palimpsest", content: "[palimpsest] ... largest messages ...", display: false }, 60),
		assistant(60, 5000, 13_000, [{ type: "toolCall", id: "c2", name: "bash", arguments: { command: "edit" } }]),
		entry({ type: "context_edit", targetId: "e3", replacement: null }, 60),
		assistant(60, 5000, 3000),
		assistant(61, 8000, 100),
	];
	const dir = mkdtempSync(join(tmpdir(), "replay-"));
	const file = join(dir, "s.jsonl");
	writeFileSync(file, entries.map((e) => `${JSON.stringify(e)}\n`).join(""));

	const [request] = replay(file);
	assert.equal(request?.noted, true);
	assert.equal(request.edits, 1);
	// The result's JSON is about 10,000 tokens, and two requests carried the context without it.
	assert.ok(Math.abs(request.saved - 10_007) < 1);
	assert.equal(request.later, 2);
	assert.ok(Math.abs(request.gain - request.saved * 2 * 2e-7) < 1e-9);
	// The prompt went from 18,002 to 8,002 tokens and the next request wrote 3,000, all but a few of them again.
	assert.ok(Math.abs(request.rewrite / 4.8e-6 - 3000) < 10);
	// An hour after the last request the whole cache had expired, and 10,000 tokens out of about 10,040 is worth it.
	assert.equal(request.planned, true);
	// Two later requests do not pay for the rewrite, so the report counts the edit as one that lost.
	assert.match(report([request]), /\| noted \| 1 \| 1 \| 1 \|/);
});
