import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import type { Message } from "@earendil-works/pi-ai";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { callTool, openSession, type SessionOptions, say, sleep, slow, type TestSession, textOf } from "./session.ts";

let t: TestSession | undefined;
afterEach(async () => {
	await t?.dispose();
	t = undefined;
});

async function open(options?: SessionOptions): Promise<TestSession> {
	t = await openSession(options);
	return t;
}

/** Requests whose newest message is a wake. */
function wakeRuns(session: TestSession): Message[][] {
	return session.requests.filter((messages) => textOf(messages.at(-1)).startsWith("[Wake "));
}

test("a one-shot wake fires once after its delay, and only once the turn in progress ends", async () => {
	const events: string[] = [];
	const record = (pi: ExtensionAPI) => {
		pi.on("agent_settled", () => void events.push("settled"));
		pi.on("message_start", ({ message }) => {
			if (message.role === "custom" && message.customType === "pi-jobs") events.push("wake");
		});
	};
	const s = await open({ before: [record] });
	const scheduled = await s.call("schedule_wake", { prompt: "check the deploy", delay: "400ms" });
	assert.equal(scheduled.isError, false, scheduled.text);
	await sleep(150);
	assert.equal(wakeRuns(s).length, 0, "it fired before its delay");

	// The wake comes due while this turn runs.
	const busy = s.prompt("busy", slow(800, say("busy turn done")));
	s.queue(say("checked"));
	await busy;
	await s.until(() => wakeRuns(s).length === 1, "the wake");
	const run = wakeRuns(s)[0] as Message[];
	assert.ok(
		run.some((message) => textOf(message) === "busy turn done"),
		"the wake arrived before the busy turn ended",
	);
	assert.deepEqual(events, ["settled", "settled", "wake", "settled"], "the wake joined a run instead of starting its own once Pi was idle");
	assert.match(textOf(run.at(-1)), /check the deploy/);

	await sleep(700);
	assert.equal(wakeRuns(s).length, 1, "the one-shot wake fired again");
	assert.match((await s.call("list_jobs", {})).text, /No wakes or background jobs/);
});

test("a recurring wake first fires one interval after scheduling, folds missed ticks into one fire, and stops at max_fires", async () => {
	const s = await open();
	await s.call("schedule_wake", { prompt: "tick", every: "500ms", max_fires: 2, label: "ticker" });
	await sleep(250);
	assert.equal(wakeRuns(s).length, 0, "it fired before one interval passed");

	// Three ticks pass while this turn runs.
	const busy = s.prompt("busy", slow(1_700, say("busy turn done")));
	s.queue(say("tock"), say("tock"));
	await busy;
	await s.until(() => wakeRuns(s).length === 1, "the first fire");
	const first = textOf(wakeRuns(s)[0]?.at(-1));
	assert.match(first, /^\[Wake w1 "ticker": every 500ms, at most 2 fires, fire 1, \d+ missed ticks? folded into this one\.\]/);

	await s.until(() => wakeRuns(s).length === 2, "the second fire");
	assert.match(textOf(wakeRuns(s)[1]?.at(-1)), /fire 2, its last/);
	await s.idle();
	await sleep(1_200);
	assert.equal(wakeRuns(s).length, 2, "it fired past max_fires");
});

test("cancelling a wake drops it, including a fire that came due during the turn", async () => {
	const s = await open();
	await s.call("schedule_wake", { prompt: "once", delay: "300ms" });
	assert.match((await s.call("cancel_job", { id: "w1" })).text, /Cancelled wake w1/);

	await s.call("schedule_wake", { prompt: "repeat", every: "300ms" });
	// w2 comes due during this turn, which cancels it.
	await s.prompt("cancel it", slow(700, callTool("cancel_job", { id: "w2" })), say("cancelled"));
	await sleep(900);
	assert.equal(wakeRuns(s).length, 0, "a cancelled wake fired");
	assert.match((await s.call("list_jobs", {})).text, /No wakes or background jobs/);
});

test("a plain prompt arrives as a message marked as the wake, not as the user", async () => {
	const s = await open();
	await s.call("schedule_wake", { prompt: "/tmp is nearly full, clean it", delay: "0s", label: "disk" }, say("on it"));
	await s.until(() => wakeRuns(s).length === 1, "the wake");
	const delivered = wakeRuns(s)[0]?.at(-1);
	assert.equal(delivered?.role, "user");
	assert.equal(
		textOf(delivered),
		'[Wake w1 "disk": once, fire 1.] You scheduled this prompt earlier. It is not a new message from the user.\n\n/tmp is nearly full, clean it',
	);
	assert.deepEqual(s.messages(), [textOf(delivered)]);
});

test("a stored extension command reaches Pi byte for byte as typed input on every fire", async () => {
	const calls: string[] = [];
	const ping = (pi: ExtensionAPI) => pi.registerCommand("ping", { description: "Record a ping", handler: async (args) => void calls.push(args) });
	const s = await open({ before: [ping] });
	const before = s.requests.length;
	await s.call("schedule_wake", { prompt: "/ping hello  there ", every: "400ms", max_fires: 2, label: "loop pinger, every 400ms" });
	await s.until(() => calls.length === 2, "two pings");
	assert.deepEqual(calls, ["hello  there ", "hello  there "]);
	assert.equal(s.requests.length, before + 2, "the command reached the model as text");
	const [first, second, ...rest] = s.messages();
	assert.equal(first, '[Wake w1 "loop pinger, every 400ms": every 400ms, at most 2 fires, fire 1.] It runs /ping hello  there  as if the user typed it.');
	assert.match(
		second ?? "",
		/^\[Wake w1 "loop pinger, every 400ms": every 400ms, at most 2 fires, fire 2, (.+, )?its last\.\] It runs \/ping hello {2}there {2}as if the user typed it\.$/,
	);
	assert.deepEqual(rest, []);
});

test("a stored /skill:name expands to the skill, after the wake's marker", async () => {
	const s = await open({ skills: { greet: "Greet the name you are given." } });
	await s.call("schedule_wake", { prompt: "/skill:greet world", delay: "0s" }, say("hello world"));
	await s.until(() => s.requests.some((messages) => textOf(messages.at(-1)).includes('<skill name="greet"')), "the skill run");
	const run = s.requests.find((messages) => textOf(messages.at(-1)).includes('<skill name="greet"')) as Message[];
	const skill = textOf(run.at(-1));
	assert.match(skill, /Greet the name you are given\.[\s\S]*<\/skill>\n\nworld$/);
	assert.equal(textOf(run.at(-2)), "[Wake w1: once, fire 1.] It runs /skill:greet world as if the user typed it.");
});

test("print mode refuses wakes and jobs instead of accepting what could never fire", async () => {
	const s = await open({ mode: "print" });
	const wake = await s.call("schedule_wake", { prompt: "later", delay: "1m" });
	assert.equal(wake.isError, true);
	assert.match(wake.text, /print mode/);
	const job = await s.call("start_job", { command: "echo hi" });
	assert.equal(job.isError, true);
	assert.match(job.text, /print mode/);
	assert.match((await s.call("list_jobs", {})).text, /No wakes or background jobs/);
});

test("a child agent refuses wakes and jobs, as its parent ends it when its run ends", async () => {
	process.env.PI_SUBAGENT_CHILD = "1";
	try {
		const s = await open();
		const wake = await s.call("schedule_wake", { prompt: "later", delay: "1m" });
		assert.equal(wake.isError, true);
		assert.match(wake.text, /child agent/);
		const job = await s.call("start_job", { command: "echo hi" });
		assert.equal(job.isError, true);
		assert.match(job.text, /child agent/);
	} finally {
		delete process.env.PI_SUBAGENT_CHILD;
	}
});

test("/reload ends every wake and says so in the reloaded session", async () => {
	const s = await open();
	await s.call("schedule_wake", { prompt: "check later", delay: "500ms", label: "later" });
	await s.session.extensionRunner.emit({ type: "session_shutdown", reason: "reload" });
	await s.session.extensionRunner.emit({ type: "session_start", reason: "reload" });
	assert.match(s.messages().at(-1) ?? "", /^\/reload ended these wakes and jobs\.[\s\S]*wake w1 "later", once/);
	await sleep(800);
	assert.equal(wakeRuns(s).length, 0, "a wake fired after /reload");
});
