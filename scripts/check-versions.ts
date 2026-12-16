// Fails when a pull request changes what a package ships but leaves its version as it is, so the change would sit
// unreleased on main. Tests, the bench, the changelog, unshipped docs, and package.json's version, scripts and
// devDependencies do not count. Set SKIP_RELEASE=1 (CI does for the skip-release label) for a change that should wait.
// Usage: node scripts/check-versions.ts <base>
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { type Manifest, packages, root } from "./workspace.ts";

const base = process.argv[2];
if (!base) throw new Error("usage: node scripts/check-versions.ts <base>");

function git(...args: string[]): string {
	return execFileSync("git", args, { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
}

const mergeBase = git("merge-base", base, "HEAD").trim();
const changed = git("diff", "--name-only", mergeBase, "HEAD").split("\n").filter(Boolean);

function baseManifest(rel: string): Manifest | undefined {
	try {
		return JSON.parse(git("show", `${mergeBase}:${rel}/package.json`));
	} catch {
		return undefined;
	}
}

/** The manifest without the fields that do not reach users. */
function shipped({ version, scripts, devDependencies, ...rest }: Manifest): string {
	return JSON.stringify(rest);
}

function ships(file: string, manifest: Manifest, before: Manifest): boolean {
	const top = file.split("/")[0];
	if (["test", "bench", "CHANGELOG.md", "tsconfig.json"].includes(top)) return false;
	if (top === "docs" && !manifest.files?.includes("docs")) return false;
	if (file === "package.json") return shipped(manifest) !== shipped(before);
	return true;
}

function newer(a: string, b: string): boolean {
	const [x, y] = [a, b].map((v) => v.split(/[.-]/).slice(0, 3).map(Number));
	for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] > y[i];
	return false;
}

const failures: string[] = [];
for (const { rel, path, manifest } of packages()) {
	if (manifest.private) continue;
	const before = baseManifest(rel);
	if (!before) continue;
	const files = changed.filter((file) => file.startsWith(`${rel}/`)).map((file) => file.slice(rel.length + 1));
	if (manifest.version !== before.version) {
		if (!newer(manifest.version, before.version)) failures.push(`${manifest.name}: version ${manifest.version} is not newer than ${before.version}`);
		const changelog = readFileSync(join(path, "CHANGELOG.md"), "utf8");
		const start = changelog.indexOf(`## [${manifest.version}]`);
		const section = changelog.slice(start).split(/^## /m)[1] ?? "";
		if (start === -1) failures.push(`${manifest.name}: CHANGELOG.md has no "## [${manifest.version}]" section`);
		else if (section.includes("TODO")) failures.push(`${manifest.name}: CHANGELOG.md's "## [${manifest.version}]" section still says TODO`);
		continue;
	}
	const shipping = files.filter((file) => ships(file, manifest, before));
	if (shipping.length && process.env.SKIP_RELEASE !== "1") {
		failures.push(`${manifest.name}: ${shipping.join(", ")} changed, but the version is still ${manifest.version}`);
	}
}

for (const failure of failures) console.error(failure);
if (failures.length) {
	console.error(
		"\nA package whose shipped files change needs a new version and a filled-in changelog section: run `node scripts/bump.ts <package> patch|minor|major`. Label the pull request skip-release to release it later.",
	);
	process.exit(1);
}
console.log("Each package that changed what it ships has a new version");
