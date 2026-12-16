import { existsSync, readdirSync, readFileSync } from "node:fs";
import { isAbsolute, join, matchesGlob, relative, resolve } from "node:path";
import { type ExtensionAPI, getAgentDir, parseFrontmatter } from "@earendil-works/pi-coding-agent";
import { piModel } from "./cursor.ts";
import { parseSettings, renderSheet } from "./settings.ts";

const SKILLS = join(import.meta.dirname, "..", "skills");
const PI_TOOLS = join(SKILLS, "poteto-mode", "references", "pi-tools.md");
const FILE_TOOLS = new Set(["read", "edit", "write"]);

const PARALLEL_CALLS =
	"If you intend to call multiple tools and there are no dependencies between the calls, make all of the independent calls in the same response, otherwise you MUST wait for previous calls to finish first to determine the dependent values.";
const TOOLS_NOTE = `pstack skills are written for Cursor. When one names a Cursor tool (Task, AskQuestion, Await), a Cursor model slug, a ~/.cursor path, or a cursor-team-kit skill, read ${PI_TOOLS} for the Pi equivalent before following it.`;

// Other pstack ports add this at session start. A subagent's session goes without it, as a Cursor subagent does.
const ROUTING = `You have pstack. Load the poteto-mode skill (read ${join(SKILLS, "poteto-mode", "SKILL.md")}) and follow it when a task meets any of these:

- it touches more than one file, or changes a signature other files call
- it involves a design or architecture choice
- it is a bug whose cause is not yet known, or a performance issue

It routes to the right pstack skill from there. For smaller tasks, such as a contained change to one file with an obvious test, a question, or a one-line edit, work directly and verify on the real artifact. When the intent is already specific, load that skill directly: tdd, architect, how, why, arena, or interrogate. The user's instructions (AGENTS.md, direct requests) take precedence.`;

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
	const skills = readSkills();
	const readSettings = () => parseSettings((pi.getSettings() as { pstack?: unknown }).pstack);

	// Cursor offers each pstack skill as /<name>; Pi offers /skill:<name>.
	for (const skill of skills) {
		pi.registerCommand(skill.name, {
			description: skill.description,
			handler: async (args) =>
				pi.sendUserMessage(`/skill:${skill.name}${args.trim() ? ` ${args.trim()}` : ""}`, { deliverAs: "followUp", expandPromptTemplates: true }),
		});
	}

	pi.on("before_agent_start", (event) => {
		const sections = event.systemPromptOptions.sections;
		sections["pstack-parallel-calls"] = PARALLEL_CALLS;
		sections["pstack-pi-tools"] = TOOLS_NOTE;
		const { config: settings } = readSettings();
		const sheet = renderSheet(settings);
		if (sheet !== undefined) sections["pstack-models"] = sheet;
		if (settings.routing && process.env.PI_SUBAGENT_CHILD !== "1") sections["pstack-routing"] = ROUTING;
	});

	// Pi has no hook that loads a skill when a file is touched, so the first matching tool result says to load it.
	const noted = new Set<string>();
	pi.on("tool_result", (event, ctx) => {
		const raw = event.input.path;
		if (!FILE_TOOLS.has(event.toolName) || event.isError || typeof raw !== "string") return;
		const path = relative(ctx.cwd, isAbsolute(raw) ? raw : resolve(ctx.cwd, raw))
			.split("\\")
			.join("/");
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
		for (const problem of readSettings().problems) ctx.ui.notify(problem, "warning");
		const oldSheet = join(getAgentDir(), "pstack-models.md");
		if (existsSync(oldSheet))
			ctx.ui.notify(
				`pi-pstack reads its model choices from the pstack key of settings.json, not ${oldSheet}. Run /setup-pstack to move them, then delete the file.`,
				"warning",
			);
		const tools = new Set(pi.getAllTools().map((tool) => tool.name));
		const missing = [
			!tools.has("subagent") && !tools.has("subagents_enable") && "pi-subagents (npm:pi-subagents)",
			!pi.getCommands().some((command) => command.source === "extension" && /^loop(:\d+)?$/.test(command.name)) && "pi-loop (npm:@holybaechu/pi-loop)",
		].filter((name) => name !== false);
		if (missing.length)
			ctx.ui.notify(`pi-pstack runs subagents and loops through other packages. Install ${missing.join(" and ")} with pi install.`, "warning");
	});
}
