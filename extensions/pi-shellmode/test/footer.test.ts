import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { chars, duration, footer, splitFooter, withFooter } from "../src/footer.ts";

describe("footer", () => {
	test("counts characters as 512, 2.1k and 48k", () => {
		assert.deepEqual([0, 512, 999, 1000, 2149, 9999, 10_000, 48_400].map(chars), ["0", "512", "999", "1.0k", "2.1k", "10.0k", "10k", "48k"]);
	});

	test("times a command as 0.3s, 12s and 2m05s", () => {
		assert.deepEqual([300, 9_940, 12_400, 59_400, 125_000].map(duration), ["0.3s", "9.9s", "12s", "59s", "2m05s"]);
	});

	test("names exit 0, or the code of Pi's status line", () => {
		assert.equal(footer("away\n", 300), "[exit 0 · 0.3s · 5 chars]");
		assert.equal(footer("oops\n\nCommand exited with code 3", 1200), "[exit 3 · 1.2s · 32 chars]");
	});

	test("goes on a line after the text, and splits off to give the text back", () => {
		for (const text of ["away\n", "away", "", "a\n\n[exit 0 · 0.1s · 1 chars]"]) {
			const written = withFooter(text, 50);
			assert.match(written, /(?:^|\n)\[exit 0 · 0\.1s · \d+ chars\]$/);
			assert.deepEqual(splitFooter(written), { text, footer: footer(text, 50) });
		}
		assert.deepEqual(splitFooter("plain"), { text: "plain", footer: undefined });
	});
});
