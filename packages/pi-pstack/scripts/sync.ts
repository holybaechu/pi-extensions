import { execFileSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { parseFrontmatter } from "@earendil-works/pi-coding-agent";

export interface Upstream {
	readonly repo: string;
	readonly path: string;
	readonly commit: string;
}

const PACKAGE_DIR = join(import.meta.dirname, "..");
const CACHE_DIR = join(PACKAGE_DIR, "node_modules", ".cache", "pi-pstack");
export const GENERATED = ["skills", "agents", "docs", "vendor"] as const;
/** Upstream skills that only work in Cursor's products. */
const SKIPPED_SKILLS = new Set(["make-bot-ui"]);
const AGENT_KEYS = new Set(["name", "description", "is_background", "model"]);
/** pstack's delegates run whole playbook steps, longer than pi-subagents' 30-minute default. */
const AGENT_EXTRAS: Readonly<Record<string, Record<string, number>>> = {
	"poteto-agent": { timeoutMs: 4 * 60 * 60 * 1000 },
};

/** A Cursor model slug such as `claude-opus-5-5-xhigh-fast`: the model id, then its effort, then an optional `-fast` tier. */
export function parseCursorModel(slug: string): { model: string; thinking?: string } {
	const match = /^(.+?)-(low|medium|high|xhigh|max)(?:-fast)?$/.exec(slug);
	return match ? { model: match[1]!, thinking: match[2]! } : { model: slug.replace(/-fast$/, "") };
}

/**
 * pi-subagents registers `package: "pstack"` agents as `pstack.<name>` and still resolves the bare name the skills write.
 * The agents load pstack skills and follow the repository's instructions, so the child keeps Pi's prompt, context files and skills.
 */
export function convertAgent(text: string, file: string): string {
	const { frontmatter, body } = parseFrontmatter<Record<string, unknown>>(text);
	const unknown = Object.keys(frontmatter).filter((key) => !AGENT_KEYS.has(key));
	if (unknown.length) throw new Error(`${file}: no pi-subagents mapping for frontmatter ${unknown.join(", ")}. Teach convertAgent in scripts/sync.ts.`);
	const { name, description, is_background: background, model } = frontmatter;
	if (typeof name !== "string" || typeof description !== "string") throw new Error(`${file}: name and description must be strings`);
	if (background !== undefined && typeof background !== "boolean") throw new Error(`${file}: is_background must be a boolean`);
	if (model !== undefined && typeof model !== "string") throw new Error(`${file}: model must be a string`);
	// pi-subagents strips the quotes around a value without unescaping it, so a value must need no escape.
	if (/["\\\n]/.test(description)) throw new Error(`${file}: the description has a quote, backslash or newline, which pi-subagents reads literally`);
	const fields: Record<string, string | number | boolean | undefined> = {
		name,
		package: "pstack",
		description,
		...(model === undefined ? {} : parseCursorModel(model)),
		async: background,
		systemPromptMode: "append",
		inheritProjectContext: true,
		inheritGlobalContext: true,
		inheritSkills: true,
		...AGENT_EXTRAS[name],
	};
	const yaml = Object.entries(fields).flatMap(([key, value]) => (value === undefined ? [] : [`${key}: ${typeof value === "string" ? `"${value}"` : value}`]));
	return `---\n${yaml.join("\n")}\n---\n\n${body.trim()}\n`;
}

export function bumpPatch(version: string): string {
	const match = /^(\d+)\.(\d+)\.(\d+)$/.exec(version);
	if (!match) throw new Error(`cannot bump version ${version}`);
	return `${match[1]}.${match[2]}.${Number(match[3]) + 1}`;
}

/** Writes the generated directories into `out` from upstream's plugin directory `plugin` and this package's `overlay`. */
export function build(plugin: string, overlay: string, out: string): void {
	cpSync(join(plugin, "skills"), join(out, "skills"), { recursive: true, filter: (from) => !SKIPPED_SKILLS.has(from.slice(join(plugin, "skills").length + 1).split(/[\\/]/)[0]!) });
	cpSync(join(overlay, "skills"), join(out, "skills"), { recursive: true });
	cpSync(join(plugin, "docs"), join(out, "docs"), { recursive: true });
	mkdirSync(join(out, "agents"));
	for (const name of readdirSync(join(plugin, "agents")).filter((n) => n.endsWith(".md"))) {
		const file = join(plugin, "agents", name);
		writeFileSync(join(out, "agents", name), convertAgent(readFileSync(file, "utf8"), file));
	}
	mkdirSync(join(out, "vendor"));
	cpSync(join(plugin, "LICENSE"), join(out, "vendor", "LICENSE"));
}

function git(args: string[], cwd?: string): string {
	return execFileSync("git", args, { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] }).trim();
}

/** A checkout of upstream's plugin directory at `upstream.commit`, fetched once and then read from the cache. */
function checkout(upstream: Upstream): string {
	const dir = join(CACHE_DIR, upstream.commit);
	if (!existsSync(dir)) {
		mkdirSync(CACHE_DIR, { recursive: true });
		const tmp = mkdtempSync(join(CACHE_DIR, "fetch-"));
		try {
			git(["init", "--quiet", tmp]);
			git(["fetch", "--quiet", "--depth", "1", "--filter=blob:none", upstream.repo, upstream.commit], tmp);
			git(["sparse-checkout", "set", upstream.path], tmp);
			git(["-c", "advice.detachedHead=false", "checkout", "--quiet", "FETCH_HEAD"], tmp);
			renameSync(tmp, dir);
		} finally {
			rmSync(tmp, { recursive: true, force: true });
		}
	}
	return join(dir, upstream.path);
}

async function github<T>(repo: string, endpoint: string): Promise<T> {
	const slug = new URL(repo).pathname.replace(/^\/|\.git$/g, "");
	const headers: Record<string, string> = { accept: "application/vnd.github+json" };
	if (process.env.GITHUB_TOKEN) headers.authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
	const response = await fetch(`https://api.github.com/repos/${slug}/${endpoint}`, { headers });
	if (!response.ok) throw new Error(`GitHub ${endpoint} for ${slug}: ${response.status} ${await response.text()}`);
	return (await response.json()) as T;
}

/** The newest commit on upstream's default branch that touches the plugin directory. */
async function latestCommit(upstream: Upstream): Promise<string> {
	const [commit] = await github<{ sha: string }[]>(upstream.repo, `commits?path=${encodeURIComponent(upstream.path)}&per_page=1`);
	if (!commit) throw new Error(`${upstream.repo} has no commit that touches ${upstream.path}`);
	return commit.sha;
}

function changelogEntry(version: string, upstream: Upstream, pluginVersion: string): string {
	const tree = `${upstream.repo.replace(/\.git$/, "")}/tree/${upstream.commit}/${upstream.path}`;
	return `## [${version}]\n\n- Sync with upstream pstack ${pluginVersion} ([${upstream.commit.slice(0, 7)}](${tree})).\n`;
}

async function main(): Promise<void> {
	const { values } = parseArgs({ options: { latest: { type: "boolean" }, commit: { type: "string" } } });
	const pinFile = join(PACKAGE_DIR, "upstream.json");
	const pinned = JSON.parse(readFileSync(pinFile, "utf8")) as Upstream;
	const commit = values.commit ?? (values.latest ? await latestCommit(pinned) : pinned.commit);
	if (!/^[0-9a-f]{40}$/.test(commit)) throw new Error(`${commit} is not a full commit SHA, which git can fetch from GitHub`);
	const upstream: Upstream = { ...pinned, commit };
	const plugin = checkout(upstream);

	const out = mkdtempSync(join(CACHE_DIR, "build-"));
	try {
		build(plugin, join(PACKAGE_DIR, "overlay"), out);
		for (const dir of GENERATED) {
			rmSync(join(PACKAGE_DIR, dir), { recursive: true, force: true });
			renameSync(join(out, dir), join(PACKAGE_DIR, dir));
		}
	} finally {
		rmSync(out, { recursive: true, force: true });
	}

	const pluginVersion = (JSON.parse(readFileSync(join(plugin, ".cursor-plugin", "plugin.json"), "utf8")) as { version: string }).version;
	if (upstream.commit !== pinned.commit) {
		// The pin goes first, so a run that dies after it cannot bump the version a second time.
		writeFileSync(pinFile, `${JSON.stringify(upstream, null, "\t")}\n`);
		const pkgFile = join(PACKAGE_DIR, "package.json");
		const pkg = readFileSync(pkgFile, "utf8");
		const version = bumpPatch((JSON.parse(pkg) as { version: string }).version);
		writeFileSync(pkgFile, pkg.replace(/("version":\s*")[^"]+/, `$1${version}`));
		const logFile = join(PACKAGE_DIR, "CHANGELOG.md");
		writeFileSync(logFile, readFileSync(logFile, "utf8").replace(/^## /m, `${changelogEntry(version, upstream, pluginVersion)}\n## `));
	}
	console.log(`pstack ${pluginVersion} at ${upstream.repo} ${upstream.commit}`);
}

if (import.meta.main) await main();
