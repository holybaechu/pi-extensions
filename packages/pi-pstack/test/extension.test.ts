import assert from "node:assert/strict";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, test } from "node:test";
import { type Context, fauxAssistantMessage, fauxProvider, fauxToolCall, getSystemMessageText } from "@earendil-works/pi-ai";
import { createAgentSession, DefaultResourceLoader, type ExtensionAPI, type ExtensionUIContext, ModelRuntime, SessionManager, SettingsManager } from "@earendil-works/pi-coding-agent";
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

async function openSession({ settings, sheet, child, subagentCalls }: { settings?: unknown; sheet?: string; child?: boolean; subagentCalls?: Record<string, unknown>[] } = {}) {
	const root = await mkdtemp(join(tmpdir(), "pi-pstack-test-"));
	const cwd = join(root, "work");
	const agentDir = join(root, "agent");
	await mkdir(cwd);
	await mkdir(agentDir);
	if (sheet !== undefined) await writeFile(join(agentDir, "pstack-models.md"), sheet);
	process.env.PI_CODING_AGENT_DIR = agentDir;
	if (child) process.env.PI_SUBAGENT_CHILD = "1";
	else delete process.env.PI_SUBAGENT_CHILD;

	const faux = fauxProvider({ models: [{ id: "faux-1" }, { id: "claude-opus-5-5" }] });
	const modelRuntime = await ModelRuntime.create({ authPath: join(agentDir, "auth.json"), modelsPath: null, allowModelNetwork: false, refreshOnCreate: false });
	modelRuntime.registerNativeProvider(faux.provider);
	const settingsManager = SettingsManager.inMemory(settings === undefined ? {} : ({ pstack: settings } as object));
	const resourceLoader = new DefaultResourceLoader({ cwd, agentDir, settingsManager, extensionFactories: [pstack, ...(subagentCalls ? [fakeSubagents(subagentCalls)] : [])], additionalSkillPaths: [join(import.meta.dirname, "..", "skills")], noSkills: true, noPromptTemplates: true, noThemes: true, noContextFiles: true });
	await resourceLoader.reload();
	const { session } = await createAgentSession({ cwd, agentDir, modelRuntime, model: faux.getModel("faux-1")!, settingsManager, sessionManager: SessionManager.inMemory(), resourceLoader });
	const notes: string[] = [];
	const uiContext = { notify: (message: string) => void notes.push(message) } as unknown as ExtensionUIContext;
	await session.bindExtensions({ uiContext, onError: ({ error }) => assert.fail(error) });

	return {
		cwd,
		notes,
		async run(prompt: string, responses: ((context: Context) => ReturnType<typeof fauxAssistantMessage>)[]): Promise<Context[]> {
			const contexts: Context[] = [];
			faux.setResponses(responses.map((respond) => (context: Context) => (contexts.push(structuredClone(context)), respond(context))));
			await session.prompt(prompt);
			// A command's handler sends its message without awaiting the run it starts.
			await new Promise((resolve) => setImmediate(resolve));
			await session.waitForIdle();
			return contexts;
		},
		async dispose() {
			session.dispose();
			await rm(root, { recursive: true, force: true, maxRetries: 5 });
		},
	};
}

function system(context: Context): string {
	return context.messages.flatMap((message) => (message.role === "system" ? [getSystemMessageText(message)] : [])).join("\n\n");
}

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
	const session = await openSession({ settings: { defaults: 3, budget: "large (xhigh)", models: { "feature, refactoring": "claude-opus-5-5-xhigh-fast", "arena runners": ["claude-fable-5-2-high", "gemini-4-neon-xhigh"] } } });
	try {
		const text = system((await session.run("hello", [reply]))[0]!);
		assert.match(text, /# defaults: 3\n# budget: large \(xhigh\)\nfeature, refactoring: claude-opus-5-5-xhigh-fast\narena runners: claude-fable-5-2-high, gemini-4-neon-xhigh/);
	} finally {
		await session.dispose();
	}
});

test("a session gets the poteto-mode routing instruction until routing is turned off, and a subagent never does", async () => {
	for (const [options, routed] of [[{}, true], [{ settings: { routing: false } }, false], [{ child: true }, false]] as const) {
		const session = await openSession(options);
		try {
			const text = system((await session.run("hello", [reply]))[0]!);
			assert.equal(/<pstack-routing>[\s\S]*poteto-mode[\\/]SKILL\.md/.test(text), routed, JSON.stringify(options));
		} finally {
			await session.dispose();
		}
	}
});

test("a malformed setting and the old sheet file each get a warning", async () => {
	const session = await openSession({ settings: { routing: "yes", models: { "bug-fix": 3 } }, sheet: "bug-fix: opus\n" });
	try {
		assert.equal(session.notes.filter((note) => note.includes("pstack.routing") || note.includes("pstack.models") || note.includes("pstack-models.md")).length, 3);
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
		const text = typeof user?.content === "string" ? user.content : (user?.content ?? []).flatMap((part) => (part.type === "text" ? [part.text] : [])).join("");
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
		const read = () => fauxAssistantMessage([fauxToolCall("read", { path: "a.ts" }, { id: `call-${Math.random()}` })], { stopReason: "toolUse" });
		const contexts = await session.run("read it twice", [read, read, reply]);
		const results = contexts.at(-1)!.messages.flatMap((message) =>
			message.role === "toolResult" ? [message.content.flatMap((part) => (part.type === "text" ? [part.text] : [])).join("\n")] : [],
		);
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
		const call = (args: Record<string, string>) => () => fauxAssistantMessage([fauxToolCall("subagent", args, { id: `call-${Math.random()}` })], { stopReason: "toolUse" });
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
