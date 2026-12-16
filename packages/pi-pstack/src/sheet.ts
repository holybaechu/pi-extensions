import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { isSessionHookOff, readSheetText } from "../vendor/model-sheet.mjs";

export interface Sheet {
	readonly text: string;
	readonly hookOff: boolean;
}

const roots = new Map<string, string>();

function projectRoot(cwd: string): string {
	let root = roots.get(cwd);
	if (root !== undefined) return root;
	try {
		root = execFileSync("git", ["rev-parse", "--show-toplevel"], { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], timeout: 10_000 }).trim();
	} catch {
		root = cwd;
	}
	roots.set(cwd, root);
	return root;
}

export function readSheet(agentDir: string, cwd: string): Sheet | undefined {
	const project = join(projectRoot(cwd), ".claude", "pstack-models.md");
	const text = readSheetText(existsSync(project) ? project : join(agentDir, "pstack-models.md"));
	return text === undefined ? undefined : { text, hookOff: isSessionHookOff(text) };
}
