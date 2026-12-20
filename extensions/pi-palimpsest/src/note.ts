import type { ProjectedSessionEntry } from "@earendil-works/pi-coding-agent";
import { count } from "./edit.ts";
import { canonical, type Line, snapshotOf } from "./lines.ts";

/** The note names no message smaller than this. */
const LARGE = 1000;

/** At most this many messages, largest first. */
const NAMED = 3;

/** The requests an edit is expected to save on. In real sessions, an edit at a new request had a median of 34 after it. */
export const LATER_REQUESTS = 30;

/** Anthropic's cache entries live 5 minutes, or 1 hour when Pi asks for long retention. Other providers keep theirs about as long. */
export function cacheTtl(env: NodeJS.ProcessEnv = process.env): number {
	return env.PI_CACHE_RETENTION === "long" ? 3_600_000 : 300_000;
}

/** What a token costs to read from the cache and to write to it, in any one unit. */
export interface Prices {
	read: number;
	write: number;
}

/** From a model's prices per million tokens. Without cache prices nothing is cached, and with no prices at all, Anthropic's ratios. */
export function pricesOf(cost: { input: number; cacheRead: number; cacheWrite: number } | undefined): Prices {
	if (!cost || cost.input <= 0) return { read: 0.1, write: 1.25 };
	if (cost.cacheRead <= 0 && cost.cacheWrite <= 0) return { read: cost.input, write: cost.input };
	return { read: cost.cacheRead, write: cost.cacheWrite > 0 ? cost.cacheWrite : cost.input };
}

export interface Plan {
	named: { line: Line; tokens: number }[];
	/** Tokens fewer on every later request. */
	saves: number;
	/** Tokens the request after the edit writes to the cache that it could otherwise have read. */
	rewrites: number;
	/** Later requests until the saving covers the rewrite. */
	breakEven: number;
}

/**
 * Which earlier messages are worth removing at a new request, if any. An edit makes the next request write the cache
 * again from the first changed message on, and from the start when the entry before that message has expired. The
 * plan starts the edit at the message that gives the most over LATER_REQUESTS, and is undefined when no start gives more
 * than the rewrite costs.
 */
export function planEdit(entries: readonly ProjectedSessionEntry[], prices: Prices, now: number, ttl: number): Plan | undefined {
	const lines = [...snapshotOf(entries).lines.values()];
	const tokens = lines.map((line) => Math.round(canonical(line.content).length / 4));
	const warm = warmFrom(entries, lines, now, ttl);
	const total = tokens.reduce((sum, n) => sum + n, 0);
	let tail = total;
	let best: (Plan & { gain: number }) | undefined;
	for (const [index, line] of lines.entries()) {
		const size = tokens[index] ?? 0;
		if (size >= LARGE) {
			const named = lines
				.slice(index)
				.map((line, offset) => ({ line, tokens: tokens[index + offset] ?? 0 }))
				.filter(({ tokens }) => tokens >= LARGE)
				.sort((a, b) => b.tokens - a.tokens)
				.slice(0, NAMED);
			const saves = named.reduce((sum, { tokens }) => sum + tokens, 0);
			const rewrites = (warm[index] ? tail : total) - saves;
			const gain = saves * LATER_REQUESTS * prices.read - rewrites * (prices.write - prices.read);
			if (gain > 0 && (!best || gain > best.gain)) {
				const breakEven = prices.read > 0 ? Math.ceil((rewrites * (prices.write - prices.read)) / (saves * prices.read)) : 1;
				best = { named, saves, rewrites, breakEven: Math.max(breakEven, 1), gain };
			}
		}
		tail -= size;
	}
	if (!best) return undefined;
	const { gain: _, ...plan } = best;
	return plan;
}

/**
 * Whether the cache entry before each line can still be read. The request that ended just before a line wrote it, and
 * the request after the line read it and kept it alive, so it expires a TTL after the later of the two.
 */
function warmFrom(entries: readonly ProjectedSessionEntry[], lines: readonly Line[], now: number, ttl: number): boolean[] {
	const requests = entries.flatMap(({ sourceEntry: entry }) => (entry.type === "message" && entry.message.role === "assistant" ? [entry.id] : []));
	const order = new Map(entries.map(({ sourceEntry }, index) => [sourceEntry.id, index]));
	const times = new Map(entries.map(({ sourceEntry }) => [sourceEntry.id, Date.parse(sourceEntry.timestamp)]));
	return lines.map((line) => {
		const at = order.get(line.id) ?? -1;
		const after = requests.find((id) => (order.get(id) ?? -1) > at);
		const before = requests.findLast((id) => (order.get(id) ?? -1) < at);
		const touched = times.get(after ?? before ?? "");
		return touched !== undefined && now - touched < ttl;
	});
}

/** A note to follow a new prompt, when an edit would pay for the cache it rewrites. */
export function requestNote(file: string, plan: Plan | undefined): string | undefined {
	if (!plan) return undefined;
	return [
		`[palimpsest] Your context file is ${file}. These are its largest messages from before this request:`,
		...plan.named.map(
			({ line, tokens }) => `- ${line.id}: ${line.role === "toolResult" ? `${line.toolName} result` : `${line.role} message`}, about ${count(tokens)} tokens`,
		),
		`Removing them saves about ${count(plan.saves)} tokens on every later request. The edit makes the next request write about ${count(plan.rewrites)} tokens to the cache again, which pays off after about ${count(plan.breakEven)} ${plan.breakEven === 1 ? "request" : "requests"}.`,
		"Before you start, remove from the file what this request does not need. Keep whatever it does need.",
	].join("\n");
}
