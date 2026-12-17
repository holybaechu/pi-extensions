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
const ROUTING = `You have pstack. Read the poteto-mode skill in full (${join(SKILLS, "poteto-mode", "SKILL.md")}), not just its first lines, when a task meets any of these:

- it touches more than one file, or changes a signature other files call
- it involves a design or architecture choice
- it is a bug whose cause is not yet known, or a performance issue

Then open the playbook it routes the task to and follow all of its steps, including deslop before each commit and the no-comments review before review or ship. For smaller tasks, such as a contained change to one file with an obvious test, a question, or a one-line edit, work directly and verify on the real artifact. When the intent is already specific, load that skill directly: tdd, architect, how, why, arena, or interrogate. The user's instructions (AGENTS.md, direct requests) take precedence.`;

const REVIEW_SKILLS = ["deslop", "no-comments", "interrogate"];
const SHIP_COMMAND = /\b(?:git(?:\s+-[Cc]\s+\S+|\s+--\S+)*\s+(?:commit|push)|gh\s+pr\s+(?:create|merge)|p?npm\s+publish)(?![\w-])/;
const SKILL_FILE = /[\\/]skills[\\/]([\w.-]+)[\\/]SKILL\.md/g;
const SKILL_COMMAND = /^\/skill:([\w.-]+)/;
const SHIP_NOTE = `pstack: no review skill (${REVIEW_SKILLS.join(", ")}) ran this session. If this change met the routing conditions, run deslop and the no-comments review before the next ship step: read ${join(SKILLS, "deslop", "SKILL.md")} and ${join(SKILLS, "no-comments", "SKILL.md")}.`;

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

	// Pi loads the extension again for each session, so this state is the session's.
	const names = new Set(skills.map((s) => s.name));
	const loaded = new Set<string>();
	let reminded = false;
	pi.on("input", (event) => {
		const name = SKILL_COMMAND.exec(event.text)?.[1];
		if (name && names.has(name)) loaded.add(name);
	});
	pi.on("tool_result", (event) => {
		for (const arg of Object.values(event.input))
			if (typeof arg === "string") for (const [, name] of arg.matchAll(SKILL_FILE)) if (names.has(name!)) loaded.add(name!);
	});
	pi.on("tool_result", (event) => {
		const command = event.input.command;
		if (reminded || event.toolName !== "bash" || event.isError || typeof command !== "string" || !SHIP_COMMAND.test(command)) return;
		if (process.env.PI_SUBAGENT_CHILD === "1" || !readSettings().config.routing || REVIEW_SKILLS.some((name) => loaded.has(name))) return;
		reminded = true;
		return { content: [...event.content, { type: "text", text: SHIP_NOTE }], structuredContent: event.structuredContent };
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
