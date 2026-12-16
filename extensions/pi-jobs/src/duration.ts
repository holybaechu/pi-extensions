const UNITS = { ms: 1, s: 1_000, m: 60_000, h: 3_600_000, d: 86_400_000 } as const;
const PART = /(\d+(?:\.\d+)?)(ms|s|m|h|d)/gy;

/** Milliseconds in a duration such as `90s`, `5m`, `1h30m` or `500ms`, or undefined when the text is not one. */
export function parseDuration(text: string): number | undefined {
	const trimmed = text.trim();
	if (trimmed === "") return undefined;
	const part = new RegExp(PART);
	let total = 0;
	let end = 0;
	for (let match = part.exec(trimmed); match !== null; match = part.exec(trimmed)) {
		total += Number(match[1]) * UNITS[match[2] as keyof typeof UNITS];
		end = part.lastIndex;
	}
	return end === trimmed.length ? Math.round(total) : undefined;
}

export function formatDuration(ms: number): string {
	if (ms < 1_000) return `${Math.max(0, Math.round(ms))}ms`;
	let rest = Math.round(ms / 1_000);
	const parts: string[] = [];
	for (const [unit, size] of [
		["d", 86_400],
		["h", 3_600],
		["m", 60],
		["s", 1],
	] as const) {
		if (rest >= size) parts.push(`${Math.floor(rest / size)}${unit}`);
		rest %= size;
	}
	return parts.join("");
}
