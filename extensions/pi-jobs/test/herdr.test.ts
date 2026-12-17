import assert from "node:assert/strict";
import { chmodSync, existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, test } from "node:test";
import { openSession, say, type TestSession } from "./session.ts";

const skip = process.platform === "win32" ? "the fake herdr is a POSIX shell script" : false;

let t: TestSession | undefined;
afterEach(async () => {
	await t?.dispose();
	t = undefined;
	for (const key of ["HERDR_ENV", "HERDR_PANE_ID", "HERDR_BIN_PATH"]) delete process.env[key];
});

const NODE = `"${process.execPath}"`;

/** A Pi session inside a fake Herdr pane, and the pi-jobs token each herdr call left, in order. */
async function openInHerdr(inHerdr = true) {
	const dir = mkdtempSync(join(tmpdir(), "pi-jobs-herdr-"));
	const calls = join(dir, "calls");
	const bin = join(dir, "herdr");
	writeFileSync(bin, `#!/bin/sh\nprintf '%s\\n' "$*" >> '${calls}'\n`);
	chmodSync(bin, 0o755);
	// These tests may themselves run inside Herdr.
	Object.assign(process.env, { HERDR_BIN_PATH: bin, HERDR_ENV: inHerdr ? "1" : "", HERDR_PANE_ID: "w1:p2" });
	t = await openSession();
	const session = t;
	const reports = () =>
		existsSync(calls)
			? readFileSync(calls, "utf8")
					.trim()
					.split("\n")
					.map((line) => {
						assert.match(line, /^pane report-metadata w1:p2 --source pi-jobs /);
						return /--token jobs=(.*?) --ttl-ms/.exec(line)?.[1] ?? (line.includes("--clear-token jobs") ? "cleared" : line);
					})
			: [];
	const shows = async (text: string) => {
		await session.until(() => reports().at(-1) === text, `herdr to show ${text}, last report ${reports().at(-1)}`);
	};
	return { session, reports, shows };
}

test("the Herdr pane shows running jobs and pending wakes, and clears when none are left", { skip }, async () => {
	const { session, shows } = await openInHerdr();
	const wake = await session.call("schedule_wake", { prompt: "check", delay: "1h" });
	await shows("⏰ 1 wake");
	const job = await session.call("start_job", { command: `${NODE} -e "setInterval(() => {}, 1000)"` });
	await shows("⚙ 1 job · ⏰ 1 wake");
	await session.call("cancel_job", { id: job.details.id });
	await shows("⏰ 1 wake");
	await session.call("cancel_job", { id: wake.details.id });
	await shows("cleared");
});

test("a job that exits on its own leaves the Herdr pane", { skip }, async () => {
	const { session, shows } = await openInHerdr();
	await session.call("start_job", { command: `${NODE} -e "setTimeout(() => {}, 300)"` }, say("seen"));
	await shows("cleared");
});

test("shutdown clears what is still pending", { skip }, async () => {
	const { session, shows } = await openInHerdr();
	await session.call("schedule_wake", { prompt: "check", every: "1h" });
	await shows("⏰ 1 wake");
	await session.shutdown();
	await shows("cleared");
});

test("outside Herdr nothing is reported", { skip }, async () => {
	const { session, reports } = await openInHerdr(false);
	await session.call("schedule_wake", { prompt: "check", delay: "1h" });
	assert.deepEqual(reports(), []);
});
