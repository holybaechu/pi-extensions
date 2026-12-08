import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { type AssistantMessage, fauxProvider, getSystemMessageText, type Message } from "@earendil-works/pi-ai";
import {
	type AgentSession,
	createAgentSession,
	type CustomMessageEntry,
	DefaultResourceLoader,
	type ExtensionAPI,
	ModelRuntime,
	type SessionEntry,
	SessionManager,
	SettingsManager,
} from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";
import palimpsest from "../src/index.ts";

export interface Request {
	readonly messages: Message[];
	readonly system: string;
}

export type Reply = (request: Request) => AssistantMessage | Promise<AssistantMessage>;

export interface FileLine {
	id: string;
	role: string;
	toolCallId?: string;
	content: unknown;
	[key: string]: unknown;
}

export interface TestSession {
	readonly session: AgentSession;
	prompt(text: string, ...replies: Reply[]): Promise<Request[]>;
	file(): string;
	readLines(): Promise<FileLine[]>;
	editLines(edit: (lines: FileLine[]) => (FileLine | string)[]): Promise<void>;
	entries(): SessionEntry[];
	statusMessages(): CustomMessageEntry[];
	dispose(): Promise<void>;
}

function echoTool(pi: ExtensionAPI) {
	pi.registerTool({
		name: "echo",
		label: "echo",
		description: "Return the text.",
		parameters: Type.Object({ text: Type.String() }),
		execute: async (_toolCallId, params) => ({ content: [{ type: "text", text: params.text }], details: undefined }),
	});
}

export async function openSession(): Promise<TestSession> {
	const root = await mkdtemp(join(tmpdir(), "palimpsest-test-"));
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
		extensionFactories: [echoTool, palimpsest],
		noSkills: true,
		noPromptTemplates: true,
		noThemes: true,
		noContextFiles: true,
	});
	await resourceLoader.reload();
	const { session } = await createAgentSession({ cwd, agentDir, modelRuntime, model: faux.getModel(), settingsManager, sessionManager: SessionManager.inMemory(), resourceLoader });
	const errors: string[] = [];
	await session.bindExtensions({ onError: ({ error }) => errors.push(error) });

	const statusMessages = () => session.sessionManager.getBranch().filter((entry): entry is CustomMessageEntry => entry.type === "custom_message" && entry.customType === "palimpsest");
	const file = () => {
		const last = statusMessages().at(-1);
		const path = typeof last?.content === "string" ? / \| file (.+)$/m.exec(last.content)?.[1] : undefined;
		if (!path) throw new Error("no status line names the context file yet");
		return path;
	};
	const readLines = async () =>
		(await readFile(file(), "utf8"))
			.split("\n")
			.filter((line) => line !== "")
			.map((line) => JSON.parse(line) as FileLine);

	return {
		session,
		async prompt(text, ...replies) {
			const requests: Request[] = [];
			faux.setResponses(
				replies.map((reply) => (context) => {
					const request = {
						messages: context.messages.filter((message): message is Message => message.role !== "system"),
						system: context.messages.flatMap((message) => (message.role === "system" ? [getSystemMessageText(message)] : [])).join("\n\n"),
					};
					requests.push(request);
					return reply(request);
				}),
			);
			await session.prompt(text);
			if (errors.length > 0) throw new Error(`extension errors: ${errors.join("; ")}`);
			if (faux.getPendingResponseCount() > 0) throw new Error(`${faux.getPendingResponseCount()} replies were not used`);
			return requests;
		},
		file,
		readLines,
		async editLines(edit) {
			await writeFile(file(), edit(await readLines()).map((line) => `${typeof line === "string" ? line : JSON.stringify(line)}\n`).join(""));
		},
		entries: () => session.sessionManager.getBranch(),
		statusMessages,
		async dispose() {
			await session.extensionRunner.emit({ type: "session_shutdown", reason: "quit" });
			session.dispose();
			await rm(root, { recursive: true, force: true, maxRetries: 5 });
		},
	};
}
