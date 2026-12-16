import { execFileSync } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { parseFrontmatter } from "@earendil-works/pi-coding-agent";

export interface Upstream {
	readonly repo: string;
	readonly tag: string;
	readonly commit: string;
}

const PACKAGE_DIR = join(import.meta.dirname, "..");
const PLUGIN = join("plugins", "pstack");
export const GENERATED = ["skills", "agents", "vendor"] as const;
const MODELS_MARKER = "<!-- models-table -->";
const VENDORED: Readonly<Record<string, string>> = {
	[join(PLUGIN, "hooks", "session-start-context.md")]: "session-start-context.md",
	[join(PLUGIN, "lib", "model-sheet.mjs")]: "model-sheet.mjs",
	[join(PLUGIN, "lib", "model-sheet.d.mts")]: "model-sheet.d.mts",
	LICENSE: "LICENSE",
	"NOTICE.md": "NOTICE.md",
	"NOTICE-skills.md": "NOTICE-skills.md",
};

const AGENT_KEYS = new Set(["name", "description"]);

/**
 * pi-subagents registers `package: "pstack"` agents as `pstack.<name>`; the `pstack:<name>` alias keeps the name the skills write.
 * The agents load pstack skills by name and follow the repository's instructions, so the child keeps Pi's prompt, context files and skills.
 */
export function convertAgent(text: string, file: string): string {
	const { frontmatter, body } = parseFrontmatter<Record<string, unknown>>(text);
	const unknown = Object.keys(frontmatter).filter((key) => !AGENT_KEYS.has(key));
	if (unknown.length) throw new Error(`${file}: no pi-subagents mapping for frontmatter ${unknown.join(", ")}. Teach convertAgent in scripts/sync.ts.`);
	const { name, description } = frontmatter;
	if (typeof name !== "string" || typeof description !== "string") throw new Error(`${file}: name and description must be strings`);
	// pi-subagents strips the quotes around a value without unescaping it, so a value must need no escape.
	if (/["\\\n]/.test(description)) throw new Error(`${file}: the description has a quote, backslash or newline, which pi-subagents reads literally`);
	const fields = {
		name,
		package: "pstack",
		aliases: `pstack:${name}`,
		description,
		systemPromptMode: "append",
		inheritProjectContext: true,
		inheritGlobalContext: true,
		inheritSkills: true,
	};
	const yaml = Object.entries(fields).map(([key, value]) => `${key}: ${typeof value === "string" ? `"${value}"` : value}`);
	return `---\n${yaml.join("\n")}\n---\n\n${body.trim()}\n`;
}

export function modelsTable(modelsJson: string): string {
	const models = (JSON.parse(modelsJson) as { pi: { models: Record<string, Record<string, string>> } }).pi.models;
	const providers = Object.keys(models);
	const aliases = Object.keys(models[providers[0]!]!);
	const row = (cells: string[]) => `| ${cells.join(" | ")} |`;
	return [
		row(["Alias", ...providers.map((p) => `\`${p}\``)]),
		row(["---", ...providers.map(() => "---")]),
		...aliases.map((alias) => row([`\`${alias}\``, ...providers.map((p) => `\`${models[p]![alias]}\``)])),
	].join("\n");
}

export function bumpPatch(version: string): string {
	const match = /^(\d+)\.(\d+)\.(\d+)$/.exec(version);
	if (!match) throw new Error(`cannot bump version ${version}`);
	return `${match[1]}.${match[2]}.${Number(match[3]) + 1}`;
}

export function build(source: string, overlay: string, out: string): void {
	const plugin = join(source, PLUGIN);
	cpSync(join(plugin, "skills"), join(out, "skills"), { recursive: true });
	cpSync(join(overlay, "skills"), join(out, "skills"), { recursive: true });
	const toolsFile = join(out, "skills", "poteto-mode", "references", "pi-tools.md");
	const tools = readFileSync(toolsFile, "utf8");
	if (!tools.includes(MODELS_MARKER)) throw new Error(`${toolsFile} lost its ${MODELS_MARKER} line`);
	writeFileSync(toolsFile, tools.replace(MODELS_MARKER, modelsTable(readFileSync(join(plugin, "models.json"), "utf8"))));

	const agentsDir = join(plugin, "agents");
	cpSync(join(overlay, "agents"), join(out, "agents"), { recursive: true });
	for (const name of readdirSync(agentsDir).filter((n) => n.endsWith(".md"))) {
		const target = join(out, "agents", name);
		if (existsSync(target)) throw new Error(`overlay/agents/${name} would replace an upstream agent`);
		writeFileSync(target, convertAgent(readFileSync(join(agentsDir, name), "utf8"), join(agentsDir, name)));
	}

	for (const [from, to] of Object.entries(VENDORED)) cpSync(join(source, from), join(out, "vendor", to));
}

function git(args: string[], cwd?: string): string {
	return execFileSync("git", args, { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] }).trim();
}

/** The commit `tag` names on `repo`, peeled when the tag is annotated. */
function tagCommit(repo: string, tag: string): string | undefined {
	return git(["ls-remote", repo, `refs/tags/${tag}`, `refs/tags/${tag}^{}`]).split("\n").filter(Boolean).at(-1)?.split("\t")[0];
}

async function latestTag(repo: string): Promise<string> {
	const slug = new URL(repo).pathname.replace(/^\/|\.git$/g, "");
	const headers: Record<string, string> = { accept: "application/vnd.github+json" };
	if (process.env.GITHUB_TOKEN) headers.authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
	const response = await fetch(`https://api.github.com/repos/${slug}/releases/latest`, { headers });
	if (!response.ok) throw new Error(`GitHub releases/latest for ${slug}: ${response.status} ${await response.text()}`);
	return ((await response.json()) as { tag_name: string }).tag_name;
}

function changelogEntry(version: string, upstream: Upstream): string {
	const tree = `${upstream.repo.replace(/\.git$/, "")}/tree/${upstream.tag}`;
	return `## [${version}]\n\n- Sync with upstream pstack [${upstream.tag}](${tree}).\n`;
}

async function main(): Promise<void> {
	const { values } = parseArgs({ options: { latest: { type: "boolean" }, tag: { type: "string" }, source: { type: "string" } } });
	const pinFile = join(PACKAGE_DIR, "upstream.json");
	const pinned = JSON.parse(readFileSync(pinFile, "utf8")) as Upstream;
	const work = mkdtempSync(join(tmpdir(), "pi-pstack-sync-"));
	try {
		let source = values.source;
		let tag: string;
		if (source) {
			tag = `v${readFileSync(join(source, "VERSION"), "utf8").trim()}`;
			if (git(["rev-parse", "HEAD"], source) !== tagCommit(pinned.repo, tag) || git(["status", "--porcelain"], source)) {
				throw new Error(`${source} must be a clean checkout of upstream's ${tag}, or CI cannot rebuild the same files`);
			}
		} else {
			tag = values.tag ?? (values.latest ? await latestTag(pinned.repo) : pinned.tag);
			source = join(work, "upstream");
			git(["-c", "advice.detachedHead=false", "clone", "--quiet", "--depth", "1", "--branch", tag, pinned.repo, source]);
		}
		const upstream: Upstream = { repo: pinned.repo, tag, commit: git(["rev-parse", "HEAD"], source) };

		const out = join(work, "out");
		build(source, join(PACKAGE_DIR, "overlay"), out);
		for (const dir of GENERATED) {
			rmSync(join(PACKAGE_DIR, dir), { recursive: true, force: true });
			cpSync(join(out, dir), join(PACKAGE_DIR, dir), { recursive: true });
		}

		if (upstream.tag !== pinned.tag || upstream.commit !== pinned.commit) {
			// The pin goes first, so a run that dies after it cannot bump the version a second time.
			writeFileSync(pinFile, `${JSON.stringify(upstream, null, "\t")}\n`);
			const pkgFile = join(PACKAGE_DIR, "package.json");
			const pkg = readFileSync(pkgFile, "utf8");
			const version = bumpPatch((JSON.parse(pkg) as { version: string }).version);
			writeFileSync(pkgFile, pkg.replace(/("version":\s*")[^"]+/, `$1${version}`));
			const logFile = join(PACKAGE_DIR, "CHANGELOG.md");
			writeFileSync(logFile, readFileSync(logFile, "utf8").replace(/^## /m, `${changelogEntry(version, upstream)}\n## `));
		}
		console.log(`pstack ${upstream.tag} (${upstream.commit})`);
	} finally {
		rmSync(work, { recursive: true, force: true });
	}
}

if (import.meta.main) await main();
