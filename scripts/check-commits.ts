// Checks that each commit in <base>..<head>, and the pull request title when PR_TITLE is set, is a Conventional Commit
// whose type and scope CONTRIBUTING.md allows. Merge commits are skipped.
// Usage: node scripts/check-commits.ts <base> <head>
import { execFileSync } from "node:child_process";
import { packages, root, scope } from "./workspace.ts";

const TYPES = ["feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert"];
const SCOPES = [...packages().map(scope), "bench", "deps"];
const HEADER = /^(?<type>[a-z]+)(?:\((?<scope>[^)]+)\))?!?: \S/;

function problem(subject: string): string | undefined {
	const match = HEADER.exec(subject);
	if (!match?.groups) return "is not `type(scope): summary`";
	const { type, scope } = match.groups;
	if (!TYPES.includes(type)) return `has type ${type}, not one of ${TYPES.join(", ")}`;
	if (scope !== undefined && !SCOPES.includes(scope)) return `has scope ${scope}, not one of ${SCOPES.join(", ")}`;
	return undefined;
}

const [base, head] = process.argv.slice(2);
if (!base || !head) throw new Error("usage: node scripts/check-commits.ts <base> <head>");

const log = execFileSync("git", ["log", "--no-merges", "--format=%h %s", `${base}..${head}`], { cwd: root, encoding: "utf8" });
const subjects = log
	.split("\n")
	.filter(Boolean)
	.map((line) => ({ what: `commit ${line.slice(0, line.indexOf(" "))}`, subject: line.slice(line.indexOf(" ") + 1) }));
if (process.env.PR_TITLE) subjects.push({ what: "pull request title", subject: process.env.PR_TITLE });

const failures = subjects.flatMap(({ what, subject }) => {
	const why = problem(subject);
	return why ? [`${what} "${subject}" ${why}`] : [];
});
for (const failure of failures) console.error(failure);
if (failures.length) {
	console.error("\nSee Commits and branches in CONTRIBUTING.md. Reword commits with `git rebase -i`, and edit the pull request title on GitHub.");
	process.exit(1);
}
console.log(`${subjects.length} subjects follow Conventional Commits`);
