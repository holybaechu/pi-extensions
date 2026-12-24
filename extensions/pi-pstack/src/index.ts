import { existsSync, readdirSync, readFileSync } from "node:fs";
import { isAbsolute, join, matchesGlob, relative, resolve } from "node:path";
import { type ExtensionAPI, type ExtensionContext, getAgentDir, parseFrontmatter } from "@earendil-works/pi-coding-agent";
import { piModel } from "./cursor.ts";
import { parseSettings, renderSheet } from "./settings.ts";

const SKILLS = join(import.meta.dirname, "..", "skills");
const PI_TOOLS = join(SKILLS, "poteto-mode", "references", "pi-tools.md");
const FILE_TOOLS = new Set(["read", "edit", "write"]);

const PARALLEL_CALLS =
	"If you intend to call multiple tools and there are no dependencies between the calls, make all of the independent calls in the same response, otherwise you MUST wait for previous calls to finish first to determine the dependent values.";
const TOOLS_NOTE = `pstack skills are written for Cursor. When one names a Cursor tool (Task, AskQuestion, Await), a Cursor model slug, a ~/.cursor path, or a cursor-team-kit skill, read ${PI_TOOLS} for the Pi equivalent before following it.`;

const POTETO_MODE = join(SKILLS, "poteto-mode", "SKILL.md");
const MODE_ENTRY = "pstack-mode";
const MODE = `poteto-mode is on for this session: the user turned it on with /poteto-mode or the pstack.potetoMode setting. Follow ${POTETO_MODE} and the playbook it routes each task to, including deslop before each commit and the no-comments review before review or ship. If the skill's text is not in your context, because you have not read it yet or compaction removed it, read that file in full before you go on. The user turns the mode off with /poteto-mode off.`;

const REVIEW_SKILLS = ["deslop", "no-comments", "interrogate"];
const SHIP_COMMAND = /\b(?:git(?:\s+-[Cc]\s+\S+|\s+--\S+)*\s+(?:commit|push)|gh\s+pr\s+(?:create|merge)|p?npm\s+publish)(?![\w-])/;
const SKILL_FILE = /[\\/]skills[\\/]([\w.-]+)[\\/]SKILL\.md/g;
const SKILL_COMMAND = /^\/skill:([\w.-]+)/;
const SHIP_NOTE = `pstack: no review skill (${REVIEW_SKILLS.join(", ")}) ran this session. poteto-mode is on, so run deslop and the no-comments review before the next ship step: read ${join(SKILLS, "deslop", "SKILL.md")} and ${join(SKILLS, "no-comments", "SKILL.md")}.`;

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

	// The latest mode entry on the branch decides, so /reload, resume and /tree each see the mode the branch last set.
	const chosenMode = (ctx: ExtensionContext) => {
		const entry = ctx.sessionManager.getBranch().findLast((e) => e.type === "custom" && e.customType === MODE_ENTRY);
		return entry?.type === "custom" ? entry.data === true : undefined;
	};
	const modeOn = (ctx: ExtensionContext) => process.env.PI_SUBAGENT_CHILD !== "1" && (chosenMode(ctx) ?? readSettings().config.potetoMode ?? false);
	// Records a choice that matches the setting too, so it still holds if the setting changes before a resume.
	const chooseMode = (ctx: ExtensionContext, on: boolean) => {
		if (chosenMode(ctx) !== on) pi.appendEntry(MODE_ENTRY, on);
	};

	// Cursor offers each pstack skill as /<name>; Pi offers /skill:<name>.
	for (const skill of skills) {
		pi.registerCommand(skill.name, {
			description:
				skill.name === "poteto-mode" ? `${skill.description} Turns poteto-mode on for the session; /poteto-mode off turns it off.` : skill.description,
			handler: async (args, ctx) => {
				if (skill.name === "poteto-mode" && args.trim() === "off") {
					chooseMode(ctx, false);
					ctx.ui.notify("poteto-mode is off for this session.", "info");
					return;
				}
				pi.sendUserMessage(`/skill:${skill.name}${args.trim() ? ` ${args.trim()}` : ""}`, { deliverAs: "followUp", expandPromptTemplates: true });
			},
		});
	}

	pi.on("before_agent_start", (event, ctx) => {
		const sections = event.systemPromptOptions.sections;
		sections["pstack-parallel-calls"] = PARALLEL_CALLS;
		sections["pstack-pi-tools"] = TOOLS_NOTE;
		const { config: settings } = readSettings();
		const sheet = renderSheet(settings);
		if (sheet !== undefined) sections["pstack-models"] = sheet;
		if (modeOn(ctx)) sections["pstack-mode"] = MODE;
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
	pi.on("input", (event, ctx) => {
		const name = SKILL_COMMAND.exec(event.text)?.[1];
		if (!name || !names.has(name)) return;
		loaded.add(name);
		if (name === "poteto-mode") chooseMode(ctx, true);
	});
	pi.on("tool_result", (event) => {
		for (const arg of Object.values(event.input))
			if (typeof arg === "string") for (const [, name] of arg.matchAll(SKILL_FILE)) if (names.has(name!)) loaded.add(name!);
	});
	pi.on("tool_result", (event, ctx) => {
		const command = event.input.command;
		if (reminded || event.toolName !== "bash" || event.isError || typeof command !== "string" || !SHIP_COMMAND.test(command)) return;
		if (!modeOn(ctx) || REVIEW_SKILLS.some((name) => loaded.has(name))) return;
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
