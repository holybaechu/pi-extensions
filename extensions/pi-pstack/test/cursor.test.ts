import assert from "node:assert/strict";
import { test } from "node:test";
import { piModel } from "../src/cursor.ts";

const REGISTRY = [
	{ provider: "anthropic", id: "claude-opus-5-5" },
	{ provider: "google", id: "gemini-4-neon" },
	{ provider: "acme", id: "reasoner-max" },
];
const known = (provider: string | undefined, id: string) => REGISTRY.some((m) => m.id === id && (provider === undefined || m.provider === provider));

test("a Cursor slug becomes the Pi id with its effort, and keeps a provider prefix", () => {
	assert.equal(piModel("claude-opus-5-5-xhigh-fast", known), "claude-opus-5-5:xhigh");
	assert.equal(piModel("gemini-4-neon-high", known), "gemini-4-neon:high");
	assert.equal(piModel("anthropic/claude-opus-5-5-high-fast", known), "anthropic/claude-opus-5-5:high");
});

test("a Pi id that looks like a slug, a value with a level, and an unknown model pass through", () => {
	assert.equal(piModel("reasoner-max", known), "reasoner-max");
	assert.equal(piModel("claude-opus-5-5:low", known), "claude-opus-5-5:low");
	assert.equal(piModel("composer-2-high", known), "composer-2-high");
	assert.equal(piModel("google/claude-opus-5-5-high", known), "google/claude-opus-5-5-high");
});
