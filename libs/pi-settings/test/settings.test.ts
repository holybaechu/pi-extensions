import assert from "node:assert/strict";
import { test } from "node:test";
import { readSettings, type Settings } from "../src/index.ts";

interface Config {
	readonly name: string;
	readonly size?: number;
}

const SETTINGS: Settings<Config> = {
	name: { rule: "a string", parse: (value) => (typeof value === "string" ? value : undefined) },
	size: { rule: "a number", parse: (value) => (typeof value === "number" ? value : undefined) },
};

const read = (raw: unknown) => readSettings("Demo", "demo", raw, SETTINGS, (given) => ({ ...given, name: given.name ?? "default" }));

test("valid settings reach the config, and missing ones take resolve's defaults", () => {
	assert.deepEqual(read({ name: "x", size: 2 }), { config: { name: "x", size: 2 }, problems: [] });
	assert.deepEqual(read(undefined), { config: { name: "default" }, problems: [] });
});

test("a wrong setting counts as left out, and says what the extension uses instead, or that it ignores it", () => {
	assert.deepEqual(read({ name: 1, size: "big" }), {
		config: { name: "default" },
		problems: ['Demo: demo.name must be a string, not 1. Demo uses "default".', 'Demo: demo.size must be a number, not "big". Demo ignores it.'],
	});
});

test("an unknown setting and a value that is no object each get a line", () => {
	assert.deepEqual(read({ nmae: "x" }).problems, ["Demo: demo.nmae is no setting of Demo, whose settings are name, size. Demo ignores it."]);
	for (const raw of [null, [], "x"]) assert.deepEqual(read(raw).problems, [`Demo: demo must be an object, not ${JSON.stringify(raw)}. Demo ignores it.`]);
});
