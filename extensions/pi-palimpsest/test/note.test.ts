import assert from "node:assert/strict";
import { test } from "node:test";
import type { ProjectedSessionEntry } from "@earendil-works/pi-coding-agent";
import { count } from "../src/edit.ts";
import { cacheTtl, planEdit, pricesOf, requestNote } from "../src/note.ts";

const MINUTE = 60_000;
const NOW = Date.parse("2026-12-20T12:00:00Z");
const TTL = 5 * MINUTE;
const ANTHROPIC = pricesOf({ input: 5, cacheRead: 0.5, cacheWrite: 6.25 });

/** A session of one tool call and result per request, each `tokens` large, the last request `ago` before now. */
function session(results: { tokens: number; ago: number }[]): ProjectedSessionEntry[] {
	return results.flatMap(({ tokens, ago }, index) => {
		const at = new Date(NOW - ago).toISOString();
		const id = `call-${index}`;
		const call = { role: "assistant", content: [{ type: "toolCall", id, name: "read", arguments: { path: `f${index}` } }], timestamp: NOW - ago };
		const result = { role: "toolResult", toolCallId: id, toolName: "read", content: [{ type: "text", text: "x".repeat(tokens * 4 - 2) }], isError: false };
		return [
			{ sourceEntry: { type: "message", id: `a${index}`, parentId: null, timestamp: at, message: call }, messages: [call] },
			{ sourceEntry: { type: "message", id: `r${index}`, parentId: null, timestamp: at, message: result }, messages: [result] },
		] as unknown as ProjectedSessionEntry[];
	});
}

test("a large result near the end of a warm cache is worth removing", () => {
	const plan = planEdit(session([...Array(20).fill({ tokens: 500, ago: 2 * MINUTE }), { tokens: 8000, ago: MINUTE }]), ANTHROPIC, NOW, TTL);
	assert.deepEqual(
		plan?.named.map(({ line }) => line.id),
		["r20"],
	);
	assert.equal(plan?.saves, 8000);
	assert.ok(plan.rewrites < 100);
	assert.equal(plan.breakEven, 1);
});

test("once the entry before a result expires, the whole context is rewritten and a small result is not worth it", () => {
	const entries = session([...Array(40).fill({ tokens: 2000, ago: 60 * MINUTE }), { tokens: 3000, ago: 40 * MINUTE }]);
	assert.equal(planEdit(entries, ANTHROPIC, NOW, TTL), undefined);
	// Within the TTL, the same edit rewrites only what follows the result.
	assert.ok(planEdit(entries, ANTHROPIC, NOW - 38 * MINUTE, TTL));
});

test("with the cache expired, a result that is most of the context still pays off", () => {
	const plan = planEdit(
		session([
			{ tokens: 3000, ago: 90 * MINUTE },
			{ tokens: 60_000, ago: 80 * MINUTE },
		]),
		ANTHROPIC,
		NOW,
		TTL,
	);
	assert.equal(plan?.saves, 63_000);
	assert.ok(plan.rewrites < 100);
});

test("the edit starts after an old large result when only a later one pays off", () => {
	const old = { tokens: 4000, ago: 50 * MINUTE };
	const filler = Array(30).fill({ tokens: 900, ago: 30 * MINUTE });
	const plan = planEdit(session([old, ...filler, { tokens: 20_000, ago: 2 * MINUTE }]), ANTHROPIC, NOW, TTL);
	assert.deepEqual(
		plan?.named.map(({ line }) => line.id),
		["r31"],
	);
});

test("prices come from the model, and without cache prices an edit costs nothing to write", () => {
	assert.deepEqual(pricesOf({ input: 3, cacheRead: 0.3, cacheWrite: 3.75 }), { read: 0.3, write: 3.75 });
	assert.deepEqual(pricesOf({ input: 2, cacheRead: 0.5, cacheWrite: 0 }), { read: 0.5, write: 2 });
	assert.deepEqual(pricesOf({ input: 2, cacheRead: 0, cacheWrite: 0 }), { read: 2, write: 2 });
	assert.deepEqual(pricesOf(undefined), { read: 0.1, write: 1.25 });
	const entries = session([...Array(40).fill({ tokens: 2000, ago: 60 * MINUTE }), { tokens: 1000, ago: 40 * MINUTE }]);
	assert.equal(planEdit(entries, pricesOf({ input: 2, cacheRead: 0, cacheWrite: 0 }), NOW, TTL)?.breakEven, 1);
});

test("the cache lives an hour with long retention", () => {
	assert.equal(cacheTtl({}), 5 * MINUTE);
	assert.equal(cacheTtl({ PI_CACHE_RETENTION: "long" }), 60 * MINUTE);
});

test("the note states the saving, the rewrite and when it pays off", () => {
	const plan = planEdit(session([...Array(20).fill({ tokens: 500, ago: 2 * MINUTE }), { tokens: 8000, ago: MINUTE }]), ANTHROPIC, NOW, TTL);
	assert.equal(
		requestNote("/tmp/c.jsonl", plan),
		[
			"[palimpsest] Your context file is /tmp/c.jsonl. These are its largest messages from before this request:",
			"- r20: read result, about 8,000 tokens",
			`Removing them saves about 8,000 tokens on every later request. The edit makes the next request write about ${count(plan?.rewrites ?? 0)} tokens to the cache again, which pays off after about 1 request.`,
			"Before you start, remove from the file what this request does not need. Keep whatever it does need.",
		].join("\n"),
	);
	assert.equal(requestNote("/tmp/c.jsonl", undefined), undefined);
});
