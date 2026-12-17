import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { afterEach, test } from "node:test";
import { type Context, fauxAssistantMessage } from "@earendil-works/pi-ai";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { callTool, openSession as openTestSession, systemText, textOf } from "@holybaechu/pi-test";
import { Type } from "typebox";
import pstack from "../src/index.ts";

const ENV = ["PI_CODING_AGENT_DIR", "PI_SUBAGENT_CHILD"] as const;
const saved = Object.fromEntries(ENV.map((name) => [name, process.env[name]]));
afterEach(() => {
	for (const name of ENV) {
		if (saved[name] === undefined) delete process.env[name];
		else process.env[name] = saved[name];
	}
});

/** Records each `subagent` call's arguments, where pi-subagents would run them. */
function fakeSubagents(calls: Record<string, unknown>[]) {
	return (pi: ExtensionAPI) =>
		pi.registerTool({
			name: "subagent",
			label: "subagent",
			description: "Run a subagent.",
			parameters: Type.Object({ agent: Type.String(), task: Type.String(), model: Type.Optional(Type.String()) }),
			execute: async (_id, params) => (calls.push({ ...params }), { content: [{ type: "text", text: "done" }], details: undefined }),
		});
}

async function openSession({
	settings,
	sheet,
	child,
	subagentCalls,
}: {
	settings?: unknown;
	sheet?: string;
	child?: boolean;
	subagentCalls?: Record<string, unknown>[];
} = {}) {
	if (child) process.env.PI_SUBAGENT_CHILD = "1";
	else delete process.env.PI_SUBAGENT_CHILD;
	const t = await openTestSession({
		extensions: [pstack, ...(subagentCalls ? [fakeSubagents(subagentCalls)] : [])],
		skillPaths: [join(import.meta.dirname, "..", "skills")],
		settings: settings === undefined ? {} : { pstack: settings },
		models: [{ id: "faux-1" }, { id: "claude-opus-5-5" }],
		async prepare({ agentDir }) {
			if (sheet !== undefined) await writeFile(join(agentDir, "pstack-models.md"), sheet);
			process.env.PI_CODING_AGENT_DIR = agentDir;
		},
	});
	return {
		cwd: t.cwd,
		notes: t.notes,
		async run(prompt: string, responses: ((context: Context) => ReturnType<typeof fauxAssistantMessage>)[]): Promise<Context[]> {
			const contexts: Context[] = [];
			t.faux.setResponses(responses.map((respond) => (context: Context) => (contexts.push(structuredClone(context)), respond(context))));
			await t.prompt(prompt);
			return contexts;
		},
		dispose: t.dispose,
	};
}

const system = (context: Context) => systemText(context.messages);

const reply = () => fauxAssistantMessage("ok");

test("every session gets the pi-tools pointer and the parallel-calls sentence", async () => {
	const session = await openSession();
	try {
		const text = system((await session.run("hello", [reply]))[0]!);
		assert.match(text, /skills[\\/]poteto-mode[\\/]references[\\/]pi-tools\.md/);
		assert.match(text, /make all of the independent calls in the same response/);
		assert.doesNotMatch(text, /<pstack-models>/);
	} finally {
		await session.dispose();
	}
});

test("the pstack setting joins the system prompt as the model sheet", async () => {
	const session = await openSession({
		settings: {
			defaults: 3,
			budget: "large (xhigh)",
			models: { "feature, refactoring": "claude-opus-5-5-xhigh-fast", "arena runners": ["claude-fable-5-2-high", "gemini-4-neon-xhigh"] },
		},
	});
	try {
		const text = system((await session.run("hello", [reply]))[0]!);
		assert.match(
			text,
			/# defaults: 3\n# budget: large \(xhigh\)\nfeature, refactoring: claude-opus-5-5-xhigh-fast\narena runners: claude-fable-5-2-high, gemini-4-neon-xhigh/,
		);
	} finally {
		await session.dispose();
	}
});

test("a session gets the poteto-mode routing instruction until routing is turned off, and a subagent never does", async () => {
	for (const [options, routed] of [
		[{}, true],
		[{ settings: { routing: false } }, false],
		[{ child: true }, false],
	] as const) {
		const session = await openSession(options);
		try {
			const text = system((await session.run("hello", [reply]))[0]!);
			assert.equal(/<pstack-routing>[\s\S]*poteto-mode[\\/]SKILL\.md/.test(text), routed, JSON.stringify(options));
		} finally {
			await session.dispose();
		}
	}
});

test("the routing instruction says to read poteto-mode in full and run its review steps", async () => {
	const session = await openSession();
	try {
		const text = system((await session.run("hello", [reply]))[0]!);
		assert.match(text, /Read the poteto-mode skill in full/);
		assert.match(text, /deslop before each commit and the no-comments review/);
	} finally {
		await session.dispose();
	}
});

test("a malformed setting and the old sheet file each get a warning", async () => {
	const session = await openSession({ settings: { routing: "yes", models: { "bug-fix": 3 } }, sheet: "bug-fix: opus\n" });
	try {
		assert.equal(
			session.notes.filter((note) => note.includes("pstack.routing") || note.includes("pstack.models") || note.includes("pstack-models.md")).length,
			3,
		);
		assert.match(system((await session.run("hello", [reply]))[0]!), /<pstack-routing>/);
	} finally {
		await session.dispose();
	}
});

test("/poteto-mode runs the poteto-mode skill with its arguments, as Cursor's command does", async () => {
	const session = await openSession();
	try {
		const [context] = await session.run("/poteto-mode fix the flaky test", [reply]);
		const user = context!.messages.findLast((message) => message.role === "user");
		const text = textOf(user);
		assert.match(text, /^<skill name="poteto-mode" location="[^"]+poteto-mode[\\/]SKILL\.md">/);
		assert.match(text, /\n\nfix the flaky test$/);
	} finally {
		await session.dispose();
	}
});

test("reading a .ts file once names the typescript-best-practices skill", async () => {
	const session = await openSession();
	try {
		await writeFile(join(session.cwd, "a.ts"), "export {};\n");
		const read = callTool("read", { path: "a.ts" });
		const contexts = await session.run("read it twice", [read, read, reply]);
		const results = contexts.at(-1)!.messages.flatMap((message) => (message.role === "toolResult" ? [textOf(message)] : []));
		assert.equal(results.length, 2);
		assert.match(results[0]!, /matches the typescript-best-practices skill's paths/);
		assert.doesNotMatch(results[1]!, /typescript-best-practices/);
	} finally {
		await session.dispose();
	}
});

test("a subagent call with Cursor's subagent type and model slug reaches pi-subagents with Pi's names", async () => {
	const calls: Record<string, unknown>[] = [];
	const session = await openSession({ subagentCalls: calls });
	try {
		const call = (args: Record<string, string>) => callTool("subagent", args);
		await session.run("delegate", [
			call({ agent: "generalPurpose", task: "t", model: "claude-opus-5-5-xhigh-fast" }),
			call({ agent: "poteto-agent", task: "t", model: "faux-1" }),
			reply,
		]);
		assert.deepEqual(calls, [
			{ agent: "delegate", task: "t", model: "claude-opus-5-5:xhigh" },
			{ agent: "poteto-agent", task: "t", model: "faux-1" },
		]);
	} finally {
		await session.dispose();
	}
});

test("a session without pi-subagents or pi-loop says which packages to install", async () => {
	const session = await openSession();
	try {
		assert.equal(session.notes.length, 1);
		assert.match(session.notes[0]!, /pi-subagents .* and pi-loop/);
	} finally {
		await session.dispose();
	}
});

const SHIP_NOTE = /no review skill \(deslop, no-comments, interrogate\) ran this session/;
const commit = callTool("bash", { command: "git commit --help >/dev/null || true" });

async function lastRequestToolResults(options: Parameters<typeof openSession>[0], prompt: string, responses: readonly ReturnType<typeof callTool>[]) {
	const session = await openSession(options);
	try {
		const contexts = await session.run(prompt, [...responses, reply]);
		return contexts.at(-1)!.messages.flatMap((message) => (message.role === "toolResult" ? [textOf(message)] : []));
	} finally {
		await session.dispose();
	}
}

test("the first git commit in a session that ran no review skill says to run deslop and no-comments, once", async () => {
	const results = await lastRequestToolResults({}, "ship it", [commit, commit]);
	assert.equal(results.length, 2);
	assert.match(results[0]!, SHIP_NOTE);
	assert.match(results[0]!, /run deslop and the no-comments review before the next ship step/);
	assert.doesNotMatch(results[1]!, SHIP_NOTE);
});

test("a git commit after reading deslop's SKILL.md, or after /skill:no-comments, has no review note", async () => {
	const deslop = join(import.meta.dirname, "..", "skills", "deslop", "SKILL.md");
	const cases = [
		["bash cat", "ship it", [callTool("bash", { command: `cat ${deslop} >/dev/null` }), commit]],
		["read", "ship it", [callTool("read", { path: deslop }), commit]],
		["/skill:", "/skill:no-comments", [commit]],
		["command", "/no-comments", [commit]],
	] as const;
	const noted: [string, boolean][] = [];
	for (const [label, prompt, responses] of cases) noted.push([label, SHIP_NOTE.test((await lastRequestToolResults({}, prompt, responses)).at(-1)!)]);
	assert.deepEqual(
		noted,
		cases.map(([label]) => [label, false]),
	);
});

test("a subagent's session and a session with routing off get no review note", async () => {
	for (const options of [{ child: true }, { settings: { routing: false } }]) {
		const results = await lastRequestToolResults(options, "ship it", [commit]);
		assert.equal(results.length, 1);
		assert.doesNotMatch(results[0]!, SHIP_NOTE, JSON.stringify(options));
	}
});
