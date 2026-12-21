// Replays real Pi sessions that ran Palimpsest, with no model calls: at each new request, whether the note came and
// whether the note in src/note.ts would come, and what the edits after it cost in cache writes against what they saved.
// Usage: node bench/replay.ts [session files or dirs...]   (default: ~/.pi/agent/sessions)
import { readdirSync, readFileSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { buildSessionProjection, type SessionEntry } from "@earendil-works/pi-coding-agent";
import { cacheTtl, LATER_REQUESTS, planEdit, pricesOf } from "../src/note.ts";

interface Usage {
	input: number;
	cacheRead: number;
	cacheWrite: number;
	cost: { input: number; cacheRead: number; cacheWrite: number };
}

export interface Request {
	session: string;
	/** Whether Palimpsest sent its note, and whether src/note.ts would. */
	noted: boolean;
	planned: boolean;
	edits: number;
	/** Tokens the edits removed, and the requests that carried the smaller context afterwards. */
	saved: number;
	later: number;
	/** Dollars the reads after the edits saved, and the dollars of cache the request after them wrote again. */
	gain: number;
	rewrite: number;
}

const tokens = (value: unknown) => JSON.stringify(value ?? "").length / 4;

export function files(paths: string[]): string[] {
	return paths.flatMap((path) =>
		statSync(path).isDirectory() ? files(readdirSync(path).map((name) => join(path, name))) : path.endsWith(".jsonl") ? [path] : [],
	);
}

function usageOf(entry: SessionEntry): Usage | undefined {
	return entry.type === "message" && entry.message.role === "assistant" ? (entry.message.usage as Usage | undefined) : undefined;
}

/** Dollars per million tokens, as the session's own requests were billed. */
function pricesIn(entries: SessionEntry[]) {
	const per = (key: "input" | "cacheRead" | "cacheWrite") => {
		const usage = entries.map(usageOf).find((usage) => usage && usage[key] > 1000 && usage.cost[key] > 0);
		return usage ? (usage.cost[key] / usage[key]) * 1e6 : 0;
	};
	return { input: per("input") || per("cacheWrite") / 1.25, cacheRead: per("cacheRead"), cacheWrite: per("cacheWrite") };
}

const prompt = (usage: Usage) => usage.input + usage.cacheRead + usage.cacheWrite;

export function replay(path: string): Request[] {
	const entries = readFileSync(path, "utf8")
		.split("\n")
		.filter(Boolean)
		.map((line) => JSON.parse(line) as SessionEntry)
		.filter((entry) => entry.type !== ("session" as string));
	if (!entries.some((entry) => entry.type === "custom_message" && entry.customType === "palimpsest")) return [];
	const byId = new Map(entries.map((entry) => [entry.id, entry]));
	const cost = pricesIn(entries);
	const prices = pricesOf(cost);
	const perToken = { read: cost.cacheRead / 1e6, write: cost.cacheWrite / 1e6 };
	const isUser = (entry: SessionEntry) => entry.type === "message" && entry.message.role === "user";
	const requests: Request[] = [];
	for (const [index, user] of entries.entries()) {
		if (!isUser(user) || !user.parentId) continue;
		const end = entries.findIndex((entry, at) => at > index && isUser(entry));
		const run = entries.slice(index + 1, end === -1 ? undefined : end);
		const noted = run.some(
			(entry) => entry.type === "custom_message" && entry.customType === "palimpsest" && String(entry.content).includes("largest messages"),
		);
		const projection = buildSessionProjection(entries, user.parentId, byId);
		const planned = planEdit(projection.entries, prices, Date.parse(user.timestamp), cacheTtl()) !== undefined;
		const request: Request = { session: path, noted, planned, edits: 0, saved: 0, later: 0, gain: 0, rewrite: 0 };
		const edits = run.filter((entry) => entry.type === "context_edit");
		if (edits.length > 0) {
			const first = entries.indexOf(edits[0] as SessionEntry);
			const last = entries.indexOf(edits.at(-1) as SessionEntry);
			for (const edit of edits) {
				if (edit.type !== "context_edit") continue;
				const target = byId.get(edit.targetId);
				const before =
					target?.type === "custom_message"
						? tokens(target.content)
						: target?.type === "message"
							? tokens((target.message as { content?: unknown }).content)
							: 0;
				const replacement = edit.replacement as { content?: unknown } | null;
				request.saved += before - (replacement ? tokens(replacement.content ?? replacement) : 0);
			}
			const prior = entries
				.slice(0, first)
				.map(usageOf)
				.filter((usage) => usage !== undefined)
				.at(-1);
			const after = entries
				.slice(last + 1)
				.map(usageOf)
				.filter((usage) => usage !== undefined);
			const next = after[0];
			if (prior && next) {
				const appended = Math.max(prompt(next) - (prompt(prior) - request.saved), 0);
				request.rewrite = Math.max(next.cacheWrite - appended, 0) * (perToken.write - perToken.read);
			}
			request.edits = edits.length;
			request.later = after.length;
			request.gain = request.saved * after.length * perToken.read;
		}
		requests.push(request);
	}
	return requests;
}

const dollars = (n: number) => `$${n.toFixed(2)}`;
const row = (label: string, group: Request[]) => {
	const edited = group.filter((request) => request.edits > 0);
	const gain = edited.reduce((sum, request) => sum + request.gain, 0);
	const rewrite = edited.reduce((sum, request) => sum + request.rewrite, 0);
	const losing = edited.filter((request) => request.rewrite > request.gain).length;
	return `| ${label} | ${group.length} | ${edited.length} | ${losing} | ${dollars(gain)} | ${dollars(rewrite)} | ${dollars(gain - rewrite)} |`;
};
export function report(requests: Request[]): string {
	const out: string[] = [];
	const noted = requests.filter((request) => request.noted);
	out.push(
		`${new Set(requests.map((request) => request.session)).size} sessions, ${requests.length} requests after the first; ${LATER_REQUESTS} later requests assumed by the note\n`,
	);
	out.push("| requests | count | with edits | edits that lost | saved by reads | cache rewritten | net |");
	out.push("|---|---|---|---|---|---|---|");
	out.push(row("noted", noted));
	out.push(
		row(
			"noted, and src/note.ts would note",
			noted.filter((request) => request.planned),
		),
	);
	out.push(
		row(
			"noted, and src/note.ts would not",
			noted.filter((request) => !request.planned),
		),
	);
	out.push(
		row(
			"not noted",
			requests.filter((request) => !request.noted),
		),
	);
	out.push(
		row(
			"not noted, and src/note.ts would note",
			requests.filter((request) => !request.noted && request.planned),
		),
	);
	return out.join("\n");
}

if (import.meta.main) {
	const roots = process.argv.slice(2);
	console.log(report(files(roots.length > 0 ? roots : [join(homedir(), ".pi", "agent", "sessions")]).flatMap(replay)));
}
