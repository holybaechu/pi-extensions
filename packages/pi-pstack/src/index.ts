import { existsSync, readdirSync, readFileSync } from "node:fs";
import { isAbsolute, join, matchesGlob, relative, resolve } from "node:path";
import { type ExtensionAPI, getAgentDir, parseFrontmatter } from "@earendil-works/pi-coding-agent";
import { readSheet } from "./sheet.ts";

const ROOT = join(import.meta.dirname, "..");
const SKILLS = join(ROOT, "skills");
const PI_TOOLS = join(SKILLS, "poteto-mode", "references", "pi-tools.md");
const MANDATE = join(ROOT, "vendor", "session-start-context.md");
const FILE_TOOLS = new Set(["read", "edit", "write"]);

const PARALLEL_CALLS =
	"If you intend to call multiple tools and there are no dependencies between the calls, make all of the independent calls in the same response, otherwise you MUST wait for previous calls to finish first to determine the dependent values.";
const TOOLS_NOTE = `pstack skills are written for Claude Code. When one names a Claude Code tool (Agent, Skill, AskUserQuestion, ScheduleWakeup), a bundled skill, or a Claude model, read ${PI_TOOLS} for the Pi equivalent before following it.`;

/** Pi lists skills by bare name, so the mandate's `pstack:<skill>` drops its prefix. An agent type such as `pstack:poteto-agent` keeps it. */
function mandate(): string {
	return readFileSync(MANDATE, "utf8").replace(/pstack:([a-z0-9-]+)/g, (token, name: string) => (existsSync(join(SKILLS, name, "SKILL.md")) ? name : token));
}

interface PathSkill {
	readonly name: string;
	readonly file: string;
	readonly globs: readonly string[];
}

function pathSkills(): PathSkill[] {
	return readdirSync(SKILLS).flatMap((name) => {
		const file = join(SKILLS, name, "SKILL.md");
		if (!existsSync(file)) return [];
		const { paths } = parseFrontmatter<{ paths?: unknown }>(readFileSync(file, "utf8")).frontmatter;
		if (paths === undefined) return [];
		if (!Array.isArray(paths) || !paths.every((g) => typeof g === "string")) throw new Error(`${file}: paths must be a list of globs`);
		return [{ name, file, globs: paths }];
	});
}

export default function pstack(pi: ExtensionAPI): void {
	// pi-subagents sets this in every child it starts. Claude Code runs no SessionStart hook for a subagent, so a child gets no mandate.
	const child = process.env.PI_SUBAGENT_CHILD === "1";
	const agentDir = getAgentDir();

	pi.on("before_agent_start", (event, ctx) => {
		const sheet = readSheet(agentDir, ctx.cwd);
		const sections = event.systemPromptOptions.sections;
		sections["pstack-parallel-calls"] = PARALLEL_CALLS;
		sections["pstack-pi-tools"] = TOOLS_NOTE;
		if (!child && !sheet?.hookOff) sections["pstack-session-start"] = mandate();
		if (sheet) sections["pstack-models"] = sheet.text;
	});

	// Pi has no hook that loads a skill when a file is touched, so the first matching tool result says to load it.
	const skills = pathSkills();
	const noted = new Set<string>();
	pi.on("tool_result", (event, ctx) => {
		const raw = event.input.path;
		if (!FILE_TOOLS.has(event.toolName) || event.isError || typeof raw !== "string") return;
		const path = relative(ctx.cwd, isAbsolute(raw) ? raw : resolve(ctx.cwd, raw)).split("\\").join("/");
		const skill = skills.find((s) => !noted.has(s.name) && s.globs.some((glob) => matchesGlob(path, glob)));
		if (!skill) return;
		noted.add(skill.name);
		const note = `pstack: ${path} matches the ${skill.name} skill's paths. Load that skill now (read ${skill.file}) and follow it while you work on this file.`;
		return { content: [...event.content, { type: "text", text: note }], structuredContent: event.structuredContent };
	});

	pi.on("session_start", (_event, ctx) => {
		if (child || !ctx.hasUI) return;
		const tools = new Set(pi.getAllTools().map((tool) => tool.name));
		const missing = [
			!tools.has("subagent") && !tools.has("subagents_enable") && "pi-subagents (npm:pi-subagents)",
			!pi.getCommands().some((command) => command.source === "extension" && /^loop(:\d+)?$/.test(command.name)) && "pi-loop (npm:@holybaechu/pi-loop)",
		].filter((name) => name !== false);
		if (missing.length) ctx.ui.notify(`pi-pstack runs subagents and loops through other packages. Install ${missing.join(" and ")} with pi install.`, "warning");
	});
}
