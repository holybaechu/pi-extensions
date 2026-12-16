// The sh shim, run against a stand-in for a standalone Pi: one Bun-compiled binary, whose `process.execPath` is Pi's
// CLI unless `BUN_BE_BUN` is set, when it runs a script as Bun does.
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { chmodSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { promisify } from "node:util";
import { fileURLToPath } from "node:url";
import { openBridge } from "../src/bridge.ts";
import { ENV, EXIT } from "../src/protocol.mjs";
import { writeShims } from "../src/shims.ts";

const DISPATCHER = fileURLToPath(new URL("../src/dispatcher.mjs", import.meta.url));

test("the sh shim runs the dispatcher when Pi is a Bun-compiled binary", {
	skip: process.platform === "win32" && "the sh shim runs in Git Bash, which this test does not start",
}, async () => {
	const bin = writeShims("shellmode");
	const fake = mkdtempSync(join(tmpdir(), "fake-pi-"));
	const pi = join(fake, "pi");
	writeFileSync(
		pi,
		`#!/bin/sh
if [ "$BUN_BE_BUN" = 1 ]; then exec ${JSON.stringify(process.execPath)} "$@"; fi
echo "Error: Unknown option: $3" >&2
exit 1
`,
	);
	chmodSync(pi, 0o755);
	const calls: { command: string; argv: string[] }[] = [];
	const bridge = await openBridge(async (call) => {
		calls.push(call);
		return { exitCode: EXIT.ok, stdout: "listed\n", stderr: "" };
	});
	try {
		const { BUN_BE_BUN: _, ...env } = process.env;
		const { stdout } = await promisify(execFile)(join(bin, "shellmode"), ["--list"], {
			env: { ...env, [ENV.node]: pi, [ENV.dispatcher]: DISPATCHER, [ENV.socket]: bridge.endpoint, [ENV.token]: bridge.token },
		});
		assert.equal(stdout, "listed\n");
		assert.deepEqual(calls, [{ command: "shellmode", argv: ["--list"] }]);
	} finally {
		await bridge.close();
		rmSync(bin, { recursive: true, force: true });
		rmSync(fake, { recursive: true, force: true });
	}
});
