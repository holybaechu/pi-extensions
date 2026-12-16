// Tests each package against a Pi other than the catalog's: `floor` runs each one on the oldest Pi its peer range
// allows, and `latest` runs all of them on the newest Pi on npm. It points the catalog at that Pi, installs, then
// typechecks and tests the packages, and puts pnpm-workspace.yaml and pnpm-lock.yaml back when it ends. Run `pnpm install` after it to restore node_modules.
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const PI = "@earendil-works/pi-coding-agent";
const CATALOG_PI = [PI, "@earendil-works/pi-ai"];
const root = join(import.meta.dirname, "..");
const shell = process.platform === "win32";

function run(cmd: string, args: string[], cwd = root): void {
	execFileSync(cmd, args, { cwd, stdio: "inherit", shell });
}

interface Pkg {
	dir: string;
	/** The oldest Pi the package's peer range allows. */
	floor: string;
}

function packages(): Pkg[] {
	return ["extensions", "libs"].flatMap((parent) =>
		readdirSync(join(root, parent)).flatMap((name) => {
			const dir = join(root, parent, name);
			const manifest = JSON.parse(readFileSync(join(dir, "package.json"), "utf8"));
			if (manifest.private) return [];
			const range: string | undefined = manifest.peerDependencies?.[PI];
			if (range === undefined) return [];
			const floor = /^>=(\d+\.\d+\.\d+)$/.exec(range)?.[1];
			if (!floor) throw new Error(`${dir}: its ${PI} peer range is ${range}, not >=<version>`);
			return [{ dir, floor }];
		}),
	);
}

function setCatalog(text: string, version: string): string {
	for (const name of CATALOG_PI) {
		const line = new RegExp(`^(\\s+"${name}":\\s*).*$`, "m");
		if (!line.test(text)) throw new Error(`pnpm-workspace.yaml's catalog has no ${name}`);
		text = text.replace(line, `$1${version}`);
	}
	return text;
}

const mode = process.argv[2];
if (mode !== "floor" && mode !== "latest") throw new Error("usage: node scripts/pi-compat.ts floor|latest");

const pkgs = packages();
const groups = new Map<string, Pkg[]>();
if (mode === "latest") {
	const latest = execFileSync("npm", ["view", PI, "version"], { encoding: "utf8", shell }).trim();
	groups.set(latest, pkgs);
} else {
	for (const pkg of pkgs) groups.set(pkg.floor, [...(groups.get(pkg.floor) ?? []), pkg]);
}

const workspaceFile = join(root, "pnpm-workspace.yaml");
const lockFile = join(root, "pnpm-lock.yaml");
const workspace = readFileSync(workspaceFile, "utf8");
const lock = readFileSync(lockFile, "utf8");
try {
	for (const [version, group] of groups) {
		console.log(`\n== Pi ${version}: ${group.map((pkg) => pkg.dir.slice(root.length + 1)).join(", ")}`);
		writeFileSync(workspaceFile, setCatalog(workspace, version));
		run("pnpm", ["install", "--no-frozen-lockfile"]);
		for (const { dir } of group) {
			run("pnpm", ["run", "typecheck"], dir);
			run("pnpm", ["run", "test"], dir);
		}
	}
} finally {
	writeFileSync(workspaceFile, workspace);
	writeFileSync(lockFile, lock);
}
