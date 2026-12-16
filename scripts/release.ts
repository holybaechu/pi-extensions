// Publishes each package whose version is not on npm yet, then gives it a GitHub release tagged <dir>@<version>.
// Run it again after a failure: it skips what is already published and released.
// --dry-run packs each pending package and runs `npm publish --dry-run`, and creates no release.
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, readdirSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const dryRun = process.argv.includes("--dry-run");
const root = join(import.meta.dirname, "..");
const out = mkdtempSync(join(tmpdir(), "release-"));
const commit = execFileSync("git", ["rev-parse", "HEAD"], { cwd: root, encoding: "utf8" }).trim();

function run(cmd: string, args: string[], cwd = root): void {
	execFileSync(cmd, args, { cwd, stdio: "inherit", shell: process.platform === "win32" });
}

function published(name: string, version: string): boolean {
	const view = spawnSync("npm", ["view", `${name}@${version}`, "version"], { encoding: "utf8", shell: process.platform === "win32" });
	if (view.status === 0) return view.stdout.trim() === version;
	if (view.stderr.includes("E404")) return false;
	throw new Error(`npm view ${name}@${version} failed:\n${view.stderr}`);
}

function released(tag: string): boolean {
	return spawnSync("gh", ["release", "view", tag], { cwd: root, stdio: "ignore" }).status === 0;
}

function changelogSection(dir: string, version: string): string {
	const changelog = readFileSync(join(dir, "CHANGELOG.md"), "utf8");
	const start = changelog.indexOf(`## [${version}]`);
	if (start === -1) throw new Error(`${dir}/CHANGELOG.md has no "## [${version}]" section`);
	const body = changelog.slice(changelog.indexOf("\n", start) + 1);
	const end = body.search(/^## /m);
	return (end === -1 ? body : body.slice(0, end)).trim();
}

for (const dir of readdirSync(join(root, "packages")).sort()) {
	const path = join(root, "packages", dir);
	const { name, version, private: isPrivate } = JSON.parse(readFileSync(join(path, "package.json"), "utf8"));
	if (isPrivate) continue;
	const tag = `${dir}@${version}`;
	const notes = changelogSection(path, version);

	if (published(name, version)) {
		console.log(`${name}@${version} is on npm`);
	} else {
		run("pnpm", ["pack", "--pack-destination", out], path);
		const tarball = join(out, `${name.replace("@", "").replace("/", "-")}-${version}.tgz`);
		run("npm", ["publish", tarball, "--access", "public", ...(dryRun ? ["--dry-run"] : [])]);
	}

	if (dryRun) console.log(`would release ${tag} at ${commit}:\n${notes}\n`);
	else if (released(tag)) console.log(`${tag} has a GitHub release`);
	else run("gh", ["release", "create", tag, "--target", commit, "--title", tag, "--notes", notes]);
}
