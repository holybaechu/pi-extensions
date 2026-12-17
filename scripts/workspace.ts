// The workspace's packages, as the release and check scripts see them.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

export const root = join(import.meta.dirname, "..");

export interface Manifest {
	name: string;
	version: string;
	private?: boolean;
	files?: string[];
	dependencies?: Record<string, string>;
	peerDependencies?: Record<string, string>;
	optionalDependencies?: Record<string, string>;
	[field: string]: unknown;
}

export interface Pkg {
	/** The package's directory name, such as pi-shellmode. Release tags start with it. */
	dir: string;
	/** The package's directory relative to the repo root, with forward slashes, such as extensions/pi-shellmode. */
	rel: string;
	path: string;
	manifest: Manifest;
}

/** Every package under extensions/ and libs/, private ones included. */
export function packages(): Pkg[] {
	return ["extensions", "libs"].flatMap((parent) =>
		readdirSync(join(root, parent)).map((dir) => {
			const path = join(root, parent, dir);
			const manifest: Manifest = JSON.parse(readFileSync(join(path, "package.json"), "utf8"));
			return { dir, rel: `${parent}/${dir}`, path, manifest };
		}),
	);
}

/** The scope a commit to the package uses: its directory name without the pi- prefix. */
export function scope(pkg: Pkg): string {
	return pkg.dir.replace(/^pi-/, "");
}
