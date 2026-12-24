// A real Pi session for tests: a faux model, the given extensions, and no resources Pi would discover on this machine.
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
	type Api,
	fauxAssistantMessage,
	type FauxModelDefinition,
	fauxProvider,
	fauxToolCall,
	getSystemMessageText,
	type Message,
	type Model,
} from "@earendil-works/pi-ai";
import {
	type AgentSession,
	createAgentSession,
	DefaultResourceLoader,
	type ExtensionFactory,
	type ExtensionUIContext,
	ModelRuntime,
	SessionManager,
	SettingsManager,
} from "@earendil-works/pi-coding-agent";

export type Faux = ReturnType<typeof fauxProvider>;

export interface Dirs {
	/** The temporary directory that holds the other two, removed on dispose. */
	readonly root: string;
	readonly cwd: string;
	readonly agentDir: string;
}

export interface SessionOptions {
	/** Extensions, in load order. */
	readonly extensions?: readonly ExtensionFactory[];
	/** Extension files Pi loads after `extensions`. */
	readonly extensionPaths?: readonly string[];
	/** Pi's settings, as settings.json holds them. */
	readonly settings?: Record<string, unknown>;
	/** Directories of skills to load. */
	readonly skillPaths?: readonly string[];
	/** Skills to write and load, each name with its body. */
	readonly skills?: Readonly<Record<string, string>>;
	/** `createAgentSession({ tools })`, as `--tools` passes it. Pi's default when left out. */
	readonly tools?: readonly string[];
	/** The faux provider's models. Its default when left out. */
	readonly models?: FauxModelDefinition[];
	/** The session's model: the first faux model when left out. */
	readonly model?: (faux: Faux, runtime: ModelRuntime) => Model<Api> | undefined;
	/** The session to start or resume. A new one in memory when left out. */
	readonly sessionManager?: SessionManager;
	/** The mode extensions see. Pi's default when left out. */
	readonly mode?: "print" | "json" | "rpc";
	/** Runs before Pi starts, such as to write files Pi reads into `agentDir`. */
	readonly prepare?: (dirs: Dirs) => void | Promise<void>;
}

export interface TestSession extends Dirs {
	readonly session: AgentSession;
	readonly faux: Faux;
	/** Each message the extensions showed with `notify`, as `<type>: <message>`. */
	readonly notes: string[];
	/** Each error an extension's handler threw. */
	readonly errors: string[];
	/** Submit text as typed, and wait until the session is idle, including any run a command started. */
	prompt(text: string): Promise<void>;
	/** Wait until the condition holds, polling. Fails at once on an extension error. */
	until(condition: () => boolean, what: string, timeoutMs?: number): Promise<void>;
	/** Emit session_shutdown, as Pi does on exit, once. */
	shutdown(): Promise<void>;
	dispose(): Promise<void>;
}

export const say = (text: string) => () => fauxAssistantMessage(text);

/** A reply that calls the tool, with a new call id each time unless given one. */
export function callTool(tool: string, args: Record<string, unknown>, id?: string) {
	return () =>
		fauxAssistantMessage(fauxToolCall(tool, args as Parameters<typeof fauxToolCall>[1], { id: id ?? `call-${tool}-${Math.random().toString(36).slice(2)}` }), {
			stopReason: "toolUse",
		});
}

export function sleep(ms: number): Promise<void> {
	return new Promise((resolve) => setTimeout(resolve, ms));
}

/** The text of a message, whatever its content shape. */
export function textOf(message: Message | undefined): string {
	if (!message) return "";
	if (typeof message.content === "string") return message.content;
	return message.content.flatMap((block) => (block.type === "text" ? [block.text] : [])).join("\n");
}

/** The text of the system messages in a request's conversation. */
export function systemText(messages: readonly { role: string }[]): string {
	return messages
		.flatMap((message) => (message.role === "system" ? [getSystemMessageText(message as Parameters<typeof getSystemMessageText>[0])] : []))
		.join("\n\n");
}

/** The conversation a request carried, without its system messages. */
export function conversation(messages: readonly { role: string }[]): Message[] {
	return messages.filter((message): message is Message => message.role !== "system");
}

export async function openSession(options: SessionOptions = {}): Promise<TestSession> {
	const root = await mkdtemp(join(tmpdir(), "pi-test-"));
	const dirs: Dirs = { root, cwd: join(root, "work"), agentDir: join(root, "agent") };
	const { cwd, agentDir } = dirs;
	await mkdir(cwd);
	await mkdir(agentDir);
	const skillPaths = [...(options.skillPaths ?? [])];
	for (const [name, body] of Object.entries(options.skills ?? {})) {
		const dir = join(root, "skills", name);
		await mkdir(dir, { recursive: true });
		await writeFile(join(dir, "SKILL.md"), `---\nname: ${name}\ndescription: A test skill named ${name}.\n---\n\n${body}\n`);
		skillPaths.push(dir);
	}
	await options.prepare?.(dirs);

	const faux = fauxProvider(options.models && { models: options.models });
	const modelRuntime = await ModelRuntime.create({ authPath: join(agentDir, "auth.json"), modelsPath: null, allowModelNetwork: false, refreshOnCreate: false });
	modelRuntime.registerNativeProvider(faux.provider);
	const model = options.model ? options.model(faux, modelRuntime) : faux.getModel();
	if (!model) throw new Error("the model option chose no model");
	const settingsManager = SettingsManager.inMemory(options.settings);
	const resourceLoader = new DefaultResourceLoader({
		cwd,
		agentDir,
		settingsManager,
		extensionFactories: [...(options.extensions ?? [])],
		additionalExtensionPaths: [...(options.extensionPaths ?? [])],
		additionalSkillPaths: skillPaths,
		noSkills: true,
		noPromptTemplates: true,
		noThemes: true,
		noContextFiles: true,
	});
	await resourceLoader.reload();
	const { session } = await createAgentSession({
		cwd,
		agentDir,
		modelRuntime,
		model,
		settingsManager,
		sessionManager: options.sessionManager ?? SessionManager.inMemory(),
		resourceLoader,
		tools: options.tools && [...options.tools],
	});

	const notes: string[] = [];
	const errors: string[] = [];
	// Only notify is stubbed, so an extension that calls any other UI method fails the test.
	const uiContext = new Proxy(
		{ notify: (message: string, type = "info") => void notes.push(`${type}: ${message}`) },
		{
			get(target, name) {
				if (name in target) return target[name as keyof typeof target];
				throw new Error(`the test UI has no ${String(name)}`);
			},
		},
	) as unknown as ExtensionUIContext;
	await session.bindExtensions({ mode: options.mode, uiContext, onError: ({ error }) => void errors.push(error) });
	const check = () => {
		if (errors.length > 0) throw new Error(`extension errors: ${errors.join("; ")}`);
	};

	let shutDown = false;
	const t: TestSession = {
		...dirs,
		session,
		faux,
		notes,
		errors,
		async prompt(text) {
			await session.prompt(text);
			// A command's handler sends its message without awaiting the run it starts.
			await new Promise((resolve) => setImmediate(resolve));
			await session.waitForIdle();
			check();
		},
		async until(condition, what, timeoutMs = 10_000) {
			const deadline = Date.now() + timeoutMs;
			while (!condition()) {
				check();
				if (Date.now() > deadline) throw new Error(`timed out waiting for ${what}`);
				await sleep(20);
			}
		},
		async shutdown() {
			if (shutDown) return;
			shutDown = true;
			await session.extensionRunner.emit({ type: "session_shutdown", reason: "quit" });
		},
		async dispose() {
			await t.shutdown();
			session.dispose();
			await rm(root, { recursive: true, force: true, maxRetries: 5 });
		},
	};
	return t;
}
