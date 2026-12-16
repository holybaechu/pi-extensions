import assert from "node:assert/strict";
import { mkdir, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fauxAssistantMessage, fauxProvider, getSystemMessageText, type Message } from "@earendil-works/pi-ai";
import { createAgentSession, DefaultResourceLoader, type ExtensionAPI, type ExtensionUIContext, ModelRuntime, SessionManager, SettingsManager } from "@earendil-works/pi-coding-agent";
import loop from "../src/index.ts";

const SKILL_DIR = join(import.meta.dirname, "..", "skills");
const SKILL_FILE = join(SKILL_DIR, "loop", "SKILL.md");
const USAGE = "Usage: /loop [interval] <prompt>";

interface Request {
	readonly user: string;
	readonly system: string;
}

/** A session on the faux model with pi-loop, its skill, and the extensions given before it. */
async function openSession(before: ((pi: ExtensionAPI) => void)[] = []) {
	const root = await mkdtemp(join(tmpdir(), "pi-loop-test-"));
	const cwd = join(root, "work");
	const agentDir = join(root, "agent");
	await mkdir(cwd);
	await mkdir(agentDir);
	const faux = fauxProvider();
	const modelRuntime = await ModelRuntime.create({ authPath: join(agentDir, "auth.json"), modelsPath: null, allowModelNetwork: false, refreshOnCreate: false });
	modelRuntime.registerNativeProvider(faux.provider);
	const settingsManager = SettingsManager.inMemory();
	const resourceLoader = new DefaultResourceLoader({
		cwd,
		agentDir,
		settingsManager,
		extensionFactories: [...before, loop],
		additionalSkillPaths: [SKILL_DIR],
		noSkills: true,
		noPromptTemplates: true,
		noThemes: true,
		noContextFiles: true,
	});
	await resourceLoader.reload();
	const { session } = await createAgentSession({ cwd, agentDir, modelRuntime, model: faux.getModel(), settingsManager, sessionManager: SessionManager.inMemory(), resourceLoader });
	const notes: string[] = [];
	// Only notify is used; any other UI call fails the test.
	const uiContext = { notify: (message: string) => void notes.push(message) } as unknown as ExtensionUIContext;
	await session.bindExtensions({ uiContext, onError: ({ error }) => assert.fail(error) });

	return {
		notes,
		/** Submit text as typed, and return the request the model got, or undefined when none came. */
		async type(text: string): Promise<Request | undefined> {
			let request: Request | undefined;
			faux.setResponses([
				(context) => {
					const last = context.messages.findLast((message): message is Message => message.role === "user");
					const content = last?.content ?? "";
					request = {
						user: typeof content === "string" ? content : content.flatMap((part) => (part.type === "text" ? [part.text] : [])).join("\n"),
						system: context.messages.flatMap((message) => (message.role === "system" ? [getSystemMessageText(message)] : [])).join("\n\n"),
					};
					return fauxAssistantMessage("ok");
				},
			]);
			await session.prompt(text);
			// A command's handler sends its message without awaiting the run it starts.
			await new Promise((resolve) => setImmediate(resolve));
			await session.waitForIdle();
			return request;
		},
		async dispose() {
			session.dispose();
			await rm(root, { recursive: true, force: true, maxRetries: 5 });
		},
	};
}

function skillBlock(user: string): { args: string } {
	const match = /^<skill name="loop" location="([^"]+)">\n[\s\S]*?\n<\/skill>(?:\n\n([\s\S]*))?$/.exec(user);
	assert.ok(match, `the model did not get the loop skill:\n${user.slice(0, 200)}`);
	assert.equal(match[1], SKILL_FILE);
	return { args: match[2] ?? "" };
}

test("/loop with arguments gives the model the skill and the arguments", async () => {
	const session = await openSession();
	try {
		const request = await session.type("/loop 5m check x");
		assert.ok(request);
		assert.equal(skillBlock(request.user).args, "5m check x");
	} finally {
		await session.dispose();
	}
});

test("an empty /loop shows the usage line and asks the model nothing", async () => {
	const session = await openSession();
	try {
		assert.equal(await session.type("/loop"), undefined);
		assert.equal(await session.type("/loop   "), undefined);
		assert.deepEqual(session.notes, [USAGE, USAGE]);
	} finally {
		await session.dispose();
	}
});

test("/skill:loop expands the same skill", async () => {
	const session = await openSession();
	try {
		const request = await session.type("/skill:loop check deploy every 5m");
		assert.ok(request);
		assert.equal(skillBlock(request.user).args, "check deploy every 5m");
	} finally {
		await session.dispose();
	}
});

test("the system prompt lists the skill, so a skill that says to use the loop skill can load it", async () => {
	const session = await openSession();
	try {
		const request = await session.type("hello");
		assert.ok(request);
		assert.ok(request.system.includes(SKILL_FILE), "the system prompt does not list the loop skill");
	} finally {
		await session.dispose();
	}
});

test("when another extension also registers /loop, bare /loop still runs the skill and the other one keeps its suffix", async () => {
	const ran: string[] = [];
	const rival = (pi: ExtensionAPI) => pi.registerCommand("loop", { description: "another loop", handler: async (args) => void ran.push(args) });
	const session = await openSession([rival]);
	try {
		const request = await session.type("/loop 30s check status");
		assert.ok(request);
		assert.equal(skillBlock(request.user).args, "30s check status");
		assert.deepEqual(ran, []);

		assert.equal(await session.type("/loop:1 stop"), undefined);
		assert.deepEqual(ran, ["stop"]);

		const suffixed = await session.type("/loop:2 1h run report");
		assert.ok(suffixed);
		assert.equal(skillBlock(suffixed.user).args, "1h run report");

		assert.equal(await session.type("/loop"), undefined);
		assert.deepEqual(session.notes, [USAGE]);
	} finally {
		await session.dispose();
	}
});
