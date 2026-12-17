import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { afterEach, test } from "node:test";
import { callTool, openSession, say, sleep, slow, type TestSession, textOf } from "./session.ts";

let t: TestSession | undefined;
const started: number[] = [];
afterEach(async () => {
	await t?.dispose();
	t = undefined;
	// A test that fails to kill its processes must not leave them holding the test runner's pipes.
	for (const pid of started.splice(0)) if (alive(pid)) process.kill(pid, "SIGKILL");
});

// Forward slashes work in Git Bash on Windows and in every POSIX shell.
const NODE = `"${process.execPath.replaceAll("\\", "/")}"`;

const SCRIPTS = {
	// Prints a line the pattern matches, then exits with code 3.
	"report.js": `console.log("starting"); setTimeout(() => console.log("READY on port 4000"), 200); setTimeout(() => process.exit(3), 500);`,
	// Starts a child process, prints both pids, and runs until killed.
	"tree.js": `const { spawn } = require("node:child_process");
const child = spawn(process.execPath, ["-e", "setInterval(() => {}, 1000)"], { stdio: "inherit" });
console.log("PIDS " + process.pid + " " + child.pid);
setInterval(() => {}, 1000);`,
	"quick.js": `console.log("done quickly");`,
};

async function open(settings?: Record<string, unknown>): Promise<TestSession> {
	t = await openSession({ settings });
	for (const [name, source] of Object.entries(SCRIPTS)) await writeFile(join(t.cwd, name), source);
	return t;
}

function alive(pid: number): boolean {
	try {
		process.kill(pid, 0);
		return true;
	} catch {
		return false;
	}
}

/** Job wakes delivered to the session, whether or not the model answered them. */
function jobWakes(session: TestSession): string[] {
	return session.messages().filter((text) => text.startsWith("[Job "));
}

/** Start tree.js and return the job's log path and the pids it printed. */
async function startTree(s: TestSession): Promise<{ log: string; pids: number[] }> {
	const result = await s.call("start_job", { command: `${NODE} tree.js`, label: "tree" });
	assert.equal(result.isError, false, result.text);
	const log = result.details.log as string;
	let pids: number[] = [];
	await s.until(() => {
		const line = existsSync(log) ? /^PIDS (\d+) (\d+)/m.exec(readFileSync(log, "utf8")) : null;
		if (line) pids = [Number(line[1]), Number(line[2])];
		return line !== null;
	}, "tree.js to print its pids");
	started.push(...pids);
	assert.ok(pids.every(alive), "tree.js is not running");
	return { log, pids };
}

test("a job wakes the agent with the lines matching its pattern, then with its exit code and output tail", async () => {
	const s = await open();
	const started = await s.call("start_job", { command: `${NODE} report.js`, notify_pattern: "^READY", label: "server" }, say("seen"), say("seen"));
	assert.match(started.text, /^Started job j1 "server", pid \d+: .+report\.js\nLog: .+j1\.log$/);
	await s.until(() => jobWakes(s).length === 2, "the match and exit wakes");
	const [match, exit] = jobWakes(s);
	assert.match(match ?? "", /^\[Job j1 "server" printed 1 line matching \/\^READY\/\. Log: .+j1\.log\]\nREADY on port 4000$/);
	assert.match(exit ?? "", /^\[Job j1 "server" exited with code 3 after \d+m?s: .+report\.js\. Log: .+\]\nLast 2 lines:\nstarting\nREADY on port 4000$/);
});

test("killing a job takes the processes it started and cancels its exit wake", async () => {
	const s = await open();
	const { pids } = await startTree(s);
	const killed = await s.call("cancel_job", { id: "j1" });
	assert.match(killed.text, /^Killed job j1/);
	await s.until(() => !pids.some(alive), "every process in the tree to exit");
	await sleep(1_500);
	assert.deepEqual(jobWakes(s), []);
	assert.match((await s.call("list_jobs", {})).text, /job j1 "tree", pid \d+, killed, exited/);
});

test("seeing a job's exit in list_jobs cancels its exit wake", async () => {
	const s = await open();
	// The job exits while this turn runs, and the agent looks at it before the turn ends.
	await s.prompt("run it", callTool("start_job", { command: `${NODE} quick.js` }), slow(2_500, callTool("list_jobs", { id: "j1" })), say("it finished"));
	const listed = s.session.state.messages.filter((message) => message.role === "toolResult").map(textOf);
	assert.match(listed.at(-1) ?? "", /exited with code 0[\s\S]*Last 1 lines:\ndone quickly/);
	await sleep(1_500);
	assert.deepEqual(jobWakes(s), []);
});

test("session shutdown kills every job's processes, cancels wakes and removes the logs", async () => {
	const s = await open();
	const { log, pids } = await startTree(s);
	await s.call("schedule_wake", { prompt: "too late", delay: "300ms" });
	const requests = s.requests.length;
	await s.shutdown();
	await s.until(() => !pids.some(alive), "every process in the tree to exit");
	await s.until(() => !existsSync(dirname(log)), "the log directory to go");
	await sleep(600);
	assert.equal(s.requests.length, requests, "a wake fired after shutdown");
});

test("a job runs as the bash tool would: after the settings' command prefix, with this session's variables", async () => {
	const s = await open({ shellCommandPrefix: "export FROM_PREFIX=yes" });
	const result = await s.call("start_job", { command: `echo "prefix=$FROM_PREFIX session=$PI_SESSION_ID"` });
	assert.equal(result.isError, false, result.text);
	await s.until(() => jobWakes(s).length === 1, "the exit wake");
	assert.equal(readFileSync(result.details.log as string, "utf8").trim(), `prefix=yes session=${s.session.sessionManager.getSessionId()}`);
});
