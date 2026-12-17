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
	piSettings,
	sheet,
	child,
	subagentCalls,
}: {
	settings?: unknown;
	piSettings?: Record<string, unknown>;
	sheet?: string;
	child?: boolean;
	subagentCalls?: Record<string, unknown>[];
} = {}) {
	if (child) process.env.PI_SUBAGENT_CHILD = "1";
	else delete process.env.PI_SUBAGENT_CHILD;
	const t = await openTestSession({
		extensions: [pstack, ...(subagentCalls ? [fakeSubagents(subagentCalls)] : [])],
		skillPaths: [join(import.meta.dirname, "..", "skills")],
		settings: { ...piSettings, ...(settings === undefined ? {} : { pstack: settings }) },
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
		reload: () => t.session.reload(),
		async compact() {
			t.faux.setResponses([() => fauxAssistantMessage("summary")]);
			await t.session.compact();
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

/** The pstack-mode section a request carried after Pi applied each mid-conversation patch, or undefined when it had none. */
function modeSection(context: Context): string | undefined {
	const patches = context.messages.flatMap((message) => {
		const sections = (message as { role: string; sections?: Record<string, string | null> }).sections;
		return message.role === "system" && sections && Object.hasOwn(sections, "pstack-mode") ? [sections["pstack-mode"]] : [];
	});
	return patches.at(-1) ?? undefined;
}
const modeOn = (context: Context) => /poteto-mode[\\/]SKILL\.md/.test(modeSection(context) ?? "");

test("poteto-mode is off until the user turns it on with /poteto-mode or /skill:poteto-mode", async () => {
	for (const [prompt, on] of [
		["hello", false],
		["/poteto-mode fix the flaky test", true],
		["/poteto-mode", true],
		["/skill:poteto-mode fix the flaky test", true],
		["/how does this work", false],
	] as const) {
		const session = await openSession();
		try {
			await session.run(prompt, [reply]);
			assert.equal(modeOn((await session.run("next task", [reply]))[0]!), on, prompt);
		} finally {
			await session.dispose();
		}
	}
});

test("the mode section says to follow poteto-mode, run its review steps, and reread it after compaction", async () => {
	const session = await openSession();
	try {
		const text = modeSection((await session.run("/poteto-mode go", [reply]))[0]!) ?? "";
		assert.match(text, /deslop before each commit and the no-comments review/);
		assert.match(text, /read it in full again/);
	} finally {
		await session.dispose();
	}
});

test("poteto-mode stays on through compaction and /reload, and /poteto-mode off turns it off", async () => {
	const session = await openSession({ piSettings: { compaction: { keepRecentTokens: 1 } } });
	try {
		await session.run("/poteto-mode go", [reply]);
		await session.compact();
		assert.ok(modeOn((await session.run("after compaction", [reply]))[0]!));
		await session.reload();
		assert.ok(modeOn((await session.run("after reload", [reply]))[0]!));
		await session.run("/poteto-mode off", []);
		assert.ok(!modeOn((await session.run("after off", [reply]))[0]!));
	} finally {
		await session.dispose();
	}
});

test("a subagent's session never turns poteto-mode on", async () => {
	const session = await openSession({ child: true });
	try {
		assert.ok(!modeOn((await session.run("/skill:poteto-mode go", [reply]))[0]!));
	} finally {
		await session.dispose();
	}
});

test("a malformed setting and the old sheet file each get a warning", async () => {
	const session = await openSession({ settings: { routing: false, models: { "bug-fix": 3 } }, sheet: "bug-fix: opus\n" });
	try {
		assert.equal(
			session.notes.filter((note) => note.includes("pstack.routing") || note.includes("pstack.models") || note.includes("pstack-models.md")).length,
			3,
		);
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

test("the first git commit in a poteto-mode session that ran no review skill says to run deslop and no-comments, once", async () => {
	const results = await lastRequestToolResults({}, "/poteto-mode ship it", [commit, commit]);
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
	for (const [label, prompt, responses] of cases) {
		const session = await openSession();
		try {
			await session.run("/poteto-mode", [reply]);
			const contexts = await session.run(prompt, [...responses, reply]);
			const results = contexts.at(-1)!.messages.flatMap((message) => (message.role === "toolResult" ? [textOf(message)] : []));
			noted.push([label, SHIP_NOTE.test(results.at(-1)!)]);
		} finally {
			await session.dispose();
		}
	}
	assert.deepEqual(
		noted,
		cases.map(([label]) => [label, false]),
	);
});

test("a subagent's session and a session without poteto-mode get no review note", async () => {
	for (const [options, prompt] of [
		[{ child: true }, "/skill:poteto-mode ship it"],
		[{}, "ship it"],
	] as const) {
		const results = await lastRequestToolResults(options, prompt, [commit]);
		assert.equal(results.length, 1);
		assert.doesNotMatch(results[0]!, SHIP_NOTE, prompt);
	}
});
