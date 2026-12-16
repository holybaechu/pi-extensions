import { execFileSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { parseArgs } from "node:util";
import { parseFrontmatter } from "@earendil-works/pi-coding-agent";
import { parseCursorModel } from "../src/cursor.ts";

export interface Upstream {
	readonly repo: string;
	readonly commit: string;
	/** The pstack plugin's directory in the repository. */
	readonly plugin: string;
	/** Skill directories from other plugins in the repository that pstack's skills call, such as cursor-team-kit's deslop. */
	readonly skills: readonly string[];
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

/** Writes the generated directories into `out` from the upstream checkout at `root` and this package's `overlay`. */
export function build(root: string, upstream: Pick<Upstream, "plugin" | "skills">, overlay: string, out: string): void {
	const plugin = join(root, upstream.plugin);
	cpSync(join(plugin, "skills"), join(out, "skills"), {
		recursive: true,
		filter: (from) => !SKIPPED_SKILLS.has(from.slice(join(plugin, "skills").length + 1).split(/[\\/]/)[0]!),
	});
	for (const dir of upstream.skills) {
		const target = join(out, "skills", basename(dir));
		if (existsSync(target)) throw new Error(`${dir} has the same name as a pstack skill`);
		cpSync(join(root, dir), target, { recursive: true });
	}
	cpSync(join(overlay, "skills"), join(out, "skills"), { recursive: true });
	// Each patch fixes an upstream file that cannot work on Pi. One that no longer applies fails the sync, so it gets a look.
	// The ceiling keeps git from finding a repository above `out`, which would make it apply relative to that repository, and
	// autocrlf off keeps the patched file in LF where git would write CRLF on Windows.
	for (const patch of readdirSync(join(overlay, "patches"))
		.filter((n) => n.endsWith(".patch"))
		.sort()) {
		try {
			execFileSync("git", ["-c", "core.autocrlf=false", "apply", join(overlay, "patches", patch)], {
				cwd: out,
				stdio: "inherit",
				env: { ...process.env, GIT_CEILING_DIRECTORIES: dirname(out) },
			});
		} catch (error) {
			throw new Error(`overlay/patches/${patch} no longer applies to upstream. Update it to the new upstream file.`, { cause: error });
		}
	}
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

/** A checkout of upstream's directories at `upstream.commit`, fetched once and then read from the cache. */
function checkout(upstream: Upstream): string {
	const dir = join(CACHE_DIR, upstream.commit);
	if (!existsSync(dir)) {
		mkdirSync(CACHE_DIR, { recursive: true });
		const tmp = mkdtempSync(join(CACHE_DIR, "fetch-"));
		try {
			git(["init", "--quiet", tmp]);
			git(["fetch", "--quiet", "--depth", "1", "--filter=blob:none", upstream.repo, upstream.commit], tmp);
			// Upstream's files, shell scripts included, keep LF endings on Windows, and the patches apply to them as written.
			git(["config", "core.autocrlf", "false"], tmp);
			git(["sparse-checkout", "set", upstream.plugin, ...upstream.skills], tmp);
			git(["-c", "advice.detachedHead=false", "checkout", "--quiet", "FETCH_HEAD"], tmp);
			renameSync(tmp, dir);
		} finally {
			rmSync(tmp, { recursive: true, force: true });
		}
	}
	// Set on every run, so a cached checkout picks up a directory added to upstream.json.
	git(["sparse-checkout", "set", upstream.plugin, ...upstream.skills], dir);
	return dir;
}

async function github<T>(repo: string, endpoint: string): Promise<T> {
	const slug = new URL(repo).pathname.replace(/^\/|\.git$/g, "");
	const headers: Record<string, string> = { accept: "application/vnd.github+json" };
	if (process.env.GITHUB_TOKEN) headers.authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
	const response = await fetch(`https://api.github.com/repos/${slug}/${endpoint}`, { headers });
	if (!response.ok) throw new Error(`GitHub ${endpoint} for ${slug}: ${response.status} ${await response.text()}`);
	return (await response.json()) as T;
}

/** The newest commit on upstream's default branch that touches the plugin or one of the other skills. */
async function latestCommit(upstream: Upstream): Promise<string> {
	type Commit = { sha: string; commit: { committer: { date: string } } };
	const heads = await Promise.all(
		[upstream.plugin, ...upstream.skills].map((path) => github<Commit[]>(upstream.repo, `commits?path=${encodeURIComponent(path)}&per_page=1`)),
	);
	const newest = heads.flat().sort((a, b) => b.commit.committer.date.localeCompare(a.commit.committer.date))[0];
	if (!newest) throw new Error(`${upstream.repo} has no commit that touches ${upstream.plugin}`);
	return newest.sha;
}

function changelogEntry(version: string, upstream: Upstream, pluginVersion: string): string {
	const tree = `${upstream.repo.replace(/\.git$/, "")}/tree/${upstream.commit}/${upstream.plugin}`;
	return `## [${version}]\n\n- Sync with upstream pstack ${pluginVersion} ([${upstream.commit.slice(0, 7)}](${tree})).\n`;
}

async function main(): Promise<void> {
	const { values } = parseArgs({ options: { latest: { type: "boolean" }, commit: { type: "string" } } });
	const pinFile = join(PACKAGE_DIR, "upstream.json");
	const pinned = JSON.parse(readFileSync(pinFile, "utf8")) as Upstream;
	const commit = values.commit ?? (values.latest ? await latestCommit(pinned) : pinned.commit);
	if (!/^[0-9a-f]{40}$/.test(commit)) throw new Error(`${commit} is not a full commit SHA, which git can fetch from GitHub`);
	const upstream: Upstream = { ...pinned, commit };
	const root = checkout(upstream);

	const out = mkdtempSync(join(CACHE_DIR, "build-"));
	try {
		build(root, upstream, join(PACKAGE_DIR, "overlay"), out);
		for (const dir of GENERATED) {
			rmSync(join(PACKAGE_DIR, dir), { recursive: true, force: true });
			cpSync(join(out, dir), join(PACKAGE_DIR, dir), { recursive: true });
		}
	} finally {
		rmSync(out, { recursive: true, force: true });
	}

	const pluginVersion = (JSON.parse(readFileSync(join(root, upstream.plugin, ".cursor-plugin", "plugin.json"), "utf8")) as { version: string }).version;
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
