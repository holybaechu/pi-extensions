// Bumps a package's version and starts its changelog section with the feat, fix and perf commits that touched the
// package since its last release tag. Rewrite the drafted lines in the changelog's own voice before you commit.
// Usage: node scripts/bump.ts <package> patch|minor|major, where <package> is a scope (shellmode), dir or npm name.
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { packages, root, scope } from "./workspace.ts";

const LEVELS = ["major", "minor", "patch"] as const;
type Level = (typeof LEVELS)[number];

const [wanted, level] = process.argv.slice(2) as [string, Level];
if (!wanted || !LEVELS.includes(level)) throw new Error("usage: node scripts/bump.ts <package> patch|minor|major");

const pkg = packages().find((p) => !p.manifest.private && [scope(p), p.dir, p.manifest.name].includes(wanted));
if (!pkg) throw new Error(`no public package is named ${wanted}`);

function git(...args: string[]): string {
	return execFileSync("git", args, { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
}

const current = pkg.manifest.version;
const parts = current.split(/[.-]/).slice(0, 3).map(Number);
const at = LEVELS.indexOf(level);
const next = parts.map((n, i) => (i < at ? n : i === at ? n + 1 : 0)).join(".");

const tag = `${pkg.dir}@${current}`;
const tagged = git("tag", "--list", tag).trim() === tag;
const range = tagged ? [`${tag}..HEAD`] : [];
const drafts = git("log", "--no-merges", "--format=%s", ...range, "--", pkg.rel)
	.split("\n")
	.flatMap((subject) => {
		const match = /^(feat|fix|perf)(?:\([^)]+\))?!?: (.+)$/.exec(subject);
		return match ? [`- ${match[2][0].toUpperCase()}${match[2].slice(1)}.`] : [];
	});

const changelogPath = join(pkg.path, "CHANGELOG.md");
const changelog = readFileSync(changelogPath, "utf8");
if (changelog.includes(`## [${next}]`)) throw new Error(`${pkg.rel}/CHANGELOG.md already has a ## [${next}] section`);
const first = changelog.search(/^## /m);
const section = `## [${next}]\n\n${(drafts.length ? drafts : ["- TODO"]).join("\n")}\n\n`;
writeFileSync(changelogPath, first === -1 ? `${changelog.trimEnd()}\n\n${section}` : changelog.slice(0, first) + section + changelog.slice(first));

const manifestPath = join(pkg.path, "package.json");
const manifestText = readFileSync(manifestPath, "utf8");
writeFileSync(manifestPath, manifestText.replace(`"version": "${current}"`, `"version": "${next}"`));

console.log(`${pkg.manifest.name} ${current} -> ${next}${tagged ? "" : ` (no ${tag} tag, so the drafts cover every commit to ${pkg.rel})`}`);
console.log(`Edit the drafted lines in ${pkg.rel}/CHANGELOG.md.`);
