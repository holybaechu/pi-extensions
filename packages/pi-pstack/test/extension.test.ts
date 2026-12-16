import assert from "node:assert/strict";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, test } from "node:test";
import { type Context, fauxAssistantMessage, fauxProvider, fauxToolCall, getSystemMessageText } from "@earendil-works/pi-ai";
import { createAgentSession, DefaultResourceLoader, type ExtensionUIContext, ModelRuntime, SessionManager, SettingsManager } from "@earendil-works/pi-coding-agent";
import pstack from "../src/index.ts";

const ENV = ["PI_CODING_AGENT_DIR", "PI_SUBAGENT_CHILD"] as const;
const saved = Object.fromEntries(ENV.map((name) => [name, process.env[name]]));
afterEach(() => {
	for (const name of ENV) {
		if (saved[name] === undefined) delete process.env[name];
		else process.env[name] = saved[name];
	}
});

async function openSession({ sheet, child = false }: { sheet?: string; child?: boolean } = {}) {
	const root = await mkdtemp(join(tmpdir(), "pi-pstack-test-"));
	const cwd = join(root, "work");
	const agentDir = join(root, "agent");
	await mkdir(cwd);
	await mkdir(agentDir);
	if (sheet !== undefined) await writeFile(join(agentDir, "pstack-models.md"), sheet);
	process.env.PI_CODING_AGENT_DIR = agentDir;
	if (child) process.env.PI_SUBAGENT_CHILD = "1";
	else delete process.env.PI_SUBAGENT_CHILD;

	const faux = fauxProvider();
	const modelRuntime = await ModelRuntime.create({ authPath: join(agentDir, "auth.json"), modelsPath: null, allowModelNetwork: false, refreshOnCreate: false });
	modelRuntime.registerNativeProvider(faux.provider);
	const settingsManager = SettingsManager.inMemory();
	const resourceLoader = new DefaultResourceLoader({ cwd, agentDir, settingsManager, extensionFactories: [pstack], noSkills: true, noPromptTemplates: true, noThemes: true, noContextFiles: true });
	await resourceLoader.reload();
	const { session } = await createAgentSession({ cwd, agentDir, modelRuntime, model: faux.getModel(), settingsManager, sessionManager: SessionManager.inMemory(), resourceLoader });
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

test("the main session gets the mandate with bare skill names, the sheet, and the pi-tools pointer", async () => {
	const session = await openSession({ sheet: "feature, refactoring: opus @high\n" });
	try {
		const [context] = await session.run("hello", [reply]);
		const text = system(context!);
		assert.match(text, /You have pstack\./);
		assert.match(text, /Invoke the `poteto-mode` skill/);
		assert.match(text, /feature, refactoring: opus @high/);
		assert.match(text, /skills[\\/]poteto-mode[\\/]references[\\/]pi-tools\.md/);
		assert.match(text, /make all of the independent calls in the same response/);
	} finally {
		await session.dispose();
	}
});

test("a subagent gets the sheet and the pointer but no mandate", async () => {
	const session = await openSession({ sheet: "bug-fix: opus\n", child: true });
	try {
		const text = system((await session.run("hello", [reply]))[0]!);
		assert.doesNotMatch(text, /You have pstack\./);
		assert.match(text, /bug-fix: opus/);
		assert.match(text, /pi-tools\.md/);
	} finally {
		await session.dispose();
	}
});

test("`session hook: off` in the sheet drops the mandate", async () => {
	const session = await openSession({ sheet: "session hook: off\n" });
	try {
		assert.doesNotMatch(system((await session.run("hello", [reply]))[0]!), /You have pstack\./);
	} finally {
		await session.dispose();
	}
});

test("a missing sheet adds no sheet section", async () => {
	const session = await openSession();
	try {
		assert.doesNotMatch(system((await session.run("hello", [reply]))[0]!), /<pstack-models>/);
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

test("a session without pi-subagents or pi-loop says which packages to install", async () => {
	const session = await openSession();
	try {
		assert.equal(session.notes.length, 1);
		assert.match(session.notes[0]!, /pi-subagents .* and pi-loop/);
	} finally {
		await session.dispose();
	}
});
