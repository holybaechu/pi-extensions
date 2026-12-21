// The line Shellmode ends each shell result with: the exit code, how long the command ran and how many characters the
// model got, as `[exit 0 · 0.3s · 2.1k chars]`. Each result's size, shown right after it, tells the model what its reads
// cost before the next one, as Freehand's footer and status line do (issue #22).

/** A count of characters as the footer shows it: 512, 2.1k, 48k. */
export function chars(count: number): string {
	if (count < 1000) return `${count}`;
	const thousands = count / 1000;
	return thousands < 10 ? `${thousands.toFixed(1)}k` : `${Math.round(thousands)}k`;
}

/** A duration as the footer shows it: 0.3s, 12s, 2m05s. */
export function duration(ms: number): string {
	const seconds = ms / 1000;
	if (seconds < 10) return `${seconds.toFixed(1)}s`;
	if (seconds < 60) return `${Math.round(seconds)}s`;
	const whole = Math.round(seconds);
	return `${Math.floor(whole / 60)}m${String(whole % 60).padStart(2, "0")}s`;
}

/** Pi's status line when the shell exited with a code other than 0. */
const EXITED = /Command exited with code (-?\d+)$/;

/** The footer for a result whose text is `text`, from a command that ran `ms`; `exit` is 0 unless Pi's status line names another. */
export function footer(text: string, ms: number): string {
	const exit = EXITED.exec(text)?.[1] ?? "0";
	return `[exit ${exit} · ${duration(ms)} · ${chars(text.length)} chars]`;
}

/** `text` with the footer after it, on a line of its own: a newline then the footer, so the text stays as it was before them. */
export function withFooter(text: string, ms: number): string {
	return `${text}${text ? "\n" : ""}${footer(text, ms)}`;
}

/** The text {@link withFooter} wrote, and its footer, or no footer when it has none. */
export function splitFooter(text: string): { text: string; footer: string | undefined } {
	const match = /(?:^|\n)(\[exit -?\d+ · [^\n\]]+ · [^\n\]]+ chars\])$/.exec(text);
	return match ? { text: text.slice(0, match.index), footer: match[1] } : { text, footer: undefined };
}
