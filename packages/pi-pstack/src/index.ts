import { existsSync, readdirSync, readFileSync } from "node:fs";
import { isAbsolute, join, matchesGlob, relative, resolve } from "node:path";
import { type ExtensionAPI, getAgentDir, parseFrontmatter } from "@earendil-works/pi-coding-agent";
import { piModel } from "./cursor.ts";

const SKILLS = join(import.meta.dirname, "..", "skills");
const PI_TOOLS = join(SKILLS, "poteto-mode", "references", "pi-tools.md");
const FILE_TOOLS = new Set(["read", "edit", "write"]);

const PARALLEL_CALLS =
	"If you intend to call multiple tools and there are no dependencies between the calls, make all of the independent calls in the same response, otherwise you MUST wait for previous calls to finish first to determine the dependent values.";
const TOOLS_NOTE = `pstack skills are written for Cursor. When one names a Cursor tool (Task, AskQuestion, Await), a Cursor model slug, a ~/.cursor path, or a cursor-team-kit skill, read ${PI_TOOLS} for the Pi equivalent before following it.`;

interface Skill {
	readonly name: string;
	readonly file: string;
	readonly description: string;
	readonly paths?: readonly string[];
}

function readSkills(): Skill[] {
	return readdirSync(SKILLS).flatMap((name) => {
		const file = join(SKILLS, name, "SKILL.md");
		if (!existsSync(file)) return [];
		const { description, paths } = parseFrontmatter<{ description?: unknown; paths?: unknown }>(readFileSync(file, "utf8")).frontmatter;
		if (typeof description !== "string") throw new Error(`${file}: description must be a string`);
		if (paths !== undefined && !(Array.isArray(paths) && paths.every((g) => typeof g === "string"))) throw new Error(`${file}: paths must be a list of globs`);
		return [{ name, file, description, paths }];
	});
}

export default function pstack(pi: ExtensionAPI): void {
	const sheetFile = join(getAgentDir(), "pstack-models.md");
	const skills = readSkills();

	// Cursor offers each pstack skill as /<name>; Pi offers /skill:<name>.
	for (const skill of skills) {
		pi.registerCommand(skill.name, {
			description: skill.description,
			handler: async (args) => pi.sendUserMessage(`/skill:${skill.name}${args.trim() ? ` ${args.trim()}` : ""}`, { deliverAs: "followUp", expandPromptTemplates: true }),
		});
	}

	pi.on("before_agent_start", (event) => {
		const sections = event.systemPromptOptions.sections;
		sections["pstack-parallel-calls"] = PARALLEL_CALLS;
		sections["pstack-pi-tools"] = TOOLS_NOTE;
		if (existsSync(sheetFile)) sections["pstack-models"] = readFileSync(sheetFile, "utf8");
	});

	// Pi has no hook that loads a skill when a file is touched, so the first matching tool result says to load it.
	const noted = new Set<string>();
	pi.on("tool_result", (event, ctx) => {
		const raw = event.input.path;
		if (!FILE_TOOLS.has(event.toolName) || event.isError || typeof raw !== "string") return;
		const path = relative(ctx.cwd, isAbsolute(raw) ? raw : resolve(ctx.cwd, raw)).split("\\").join("/");
		const skill = skills.find((s) => !noted.has(s.name) && s.paths?.some((glob) => matchesGlob(path, glob)));
		if (!skill) return;
		noted.add(skill.name);
		const note = `pstack: ${path} matches the ${skill.name} skill's paths. Load that skill now (read ${skill.file}) and follow it while you work on this file.`;
		return { content: [...event.content, { type: "text", text: note }], structuredContent: event.structuredContent };
	});

	// pstack's skills name Cursor's subagent type and model slugs. pi-subagents takes Pi's names, so translate them on the way in.
	pi.on("tool_call", (event, ctx) => {
		if (event.toolName !== "subagent") return;
		const input = event.input;
		if (input.agent === "generalPurpose") input.agent = "delegate";
		if (typeof input.model === "string") {
			const models = ctx.modelRegistry.getAll();
			input.model = piModel(input.model, (provider, id) => models.some((m) => m.id === id && (provider === undefined || m.provider === provider)));
		}
	});

	pi.on("session_start", (_event, ctx) => {
		if (process.env.PI_SUBAGENT_CHILD === "1" || !ctx.hasUI) return;
		const tools = new Set(pi.getAllTools().map((tool) => tool.name));
		const missing = [
			!tools.has("subagent") && !tools.has("subagents_enable") && "pi-subagents (npm:pi-subagents)",
			!pi.getCommands().some((command) => command.source === "extension" && /^loop(:\d+)?$/.test(command.name)) && "pi-loop (npm:@holybaechu/pi-loop)",
		].filter((name) => name !== false);
		if (missing.length) ctx.ui.notify(`pi-pstack runs subagents and loops through other packages. Install ${missing.join(" and ")} with pi install.`, "warning");
	});
}
