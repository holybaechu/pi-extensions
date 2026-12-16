// Caps the text a shell call returns to the model as Pi's shell tools cap their output: over the line or byte limit, the
// model gets the end, then a line that says which lines it sees and gives a command, in the shell's syntax, that prints
// the lines before them from a file with the full output. That line also stands in for Pi's own note. Lines count as Pi
// counts them. Pi cuts the shell's own output first, at its own limits, which are the default cap, so the cap mostly
// bites on the view of each nested call's JSON (src/render.ts), which the model gets unless only the shell's text fits.
import { randomBytes } from "node:crypto";
import { writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES, truncateTail } from "@earendil-works/pi-coding-agent";
import type { Shell } from "./command.ts";
import type { ShellResult } from "./transport.ts";

export interface OutputCap {
	readonly maxLines: number;
	readonly maxBytes: number;
}

/** Pi's own limits: 2,000 lines and 50 KiB. */
export const DEFAULT_OUTPUT_CAP: OutputCap = { maxBytes: DEFAULT_MAX_BYTES, maxLines: DEFAULT_MAX_LINES };

/** What Pi's shell tools say about truncating their output, which a smaller cap makes untrue. A test pins it to Pi's words. */
export const PI_LIMIT = "Output is truncated to last 2000 lines or 50KB (whichever is hit first). If truncated, full output is saved to a temp file.";

const size = (bytes: number): string => (bytes % 1024 ? `${bytes} bytes` : `${bytes / 1024}KB`);

/**
 * A shell tool's description with {@link PI_LIMIT} told in the cap's terms. Pi cuts the shell's text first, so each
 * limit is the smaller of the cap's and Pi's. A cap no tighter than Pi's on either leaves Pi's words, which stay the
 * better account of it, as does a Pi that words it otherwise.
 */
export function describeCap(description: string, { maxLines, maxBytes }: OutputCap): string {
	if (maxLines >= DEFAULT_MAX_LINES && maxBytes >= DEFAULT_MAX_BYTES) return description;
	const limits = `${Math.min(maxLines, DEFAULT_MAX_LINES)} lines or ${size(Math.min(maxBytes, DEFAULT_MAX_BYTES))}`;
	return description.replace(PI_LIMIT, () => `Output over ${limits} keeps its end and names a temp file with the full output.`);
}

/** Lines `from` to `total` of a file of `total` lines, line `from` only its end when `partial`. */
interface FileLines {
	readonly from: number;
	readonly total: number;
	readonly partial: boolean;
}

/** Where Pi's shell tool kept only the end of the output: its note, the lines it kept, and its file, if it saved one. */
interface PiCut extends FileLines {
	readonly note: string;
	readonly file: string | undefined;
}

/** Pi's status line, after the output and after Pi's note, when the command failed, timed out, was aborted, or has no exit code. */
const PI_STATUS = /(?:^|\n\n)Command (?:exited with code -?\d+|aborted|timed out after [^\n]*|terminated without an exit code)$/;

/** The note Pi's shell tool puts after the output it cut: the lines it kept, and the file it saved the output to or why it could not. */
const PI_NOTE =
	/\n\n\[Showing (?:lines (\d+)-\d+ of (\d+)(?: \([^\n)]* limit\))?|last [^\n]* of line (\d+) \(line is [^\n)]*\))\. (?:Full output: ([^\n]*)|Could not save the full output: [^\n]*)\]$/;

/** A shell tool's text as Pi writes it: the output, Pi's note if Pi cut it, and Pi's status line or "". */
function splitShellText(text: string): { output: string; pi: PiCut | undefined; status: string } {
	const status = PI_STATUS.exec(text)?.[0] ?? "";
	const rest = text.slice(0, text.length - status.length);
	const note = PI_NOTE.exec(rest);
	if (!note) return { output: rest, pi: undefined, status };
	const [raw, from, total, line, file] = note;
	const pi = { note: raw, from: Number(from ?? line), total: Number(total ?? line), partial: line !== undefined, file };
	return { output: rest.slice(0, note.index), pi, status };
}

/**
 * Runs a shell call and shows the model each text it returns, a thrown error's message included: `view` of the output
 * when that fits the cap, else the output itself when that fits, else the end of the view, with a line that names a file
 * holding the output itself. When Pi cut the output, that file is Pi's, and when no file holds the output, as Pi or this
 * could not save one, the view stays whole. With the cap `false`, the model gets the view. Everything else in the result
 * stays as it was.
 */
export async function capOutput(
	run: () => Promise<ShellResult>,
	cap: OutputCap | false,
	shell: Shell,
	view: (text: string) => string = (text) => text,
): Promise<ShellResult> {
	let result: ShellResult;
	try {
		result = await run();
	} catch (error) {
		if (!(error instanceof Error)) throw error;
		const message = await capText(error.message, cap, shell, view);
		throw message === error.message ? error : new Error(message, { cause: error });
	}
	const content = await Promise.all(
		result.content.map(async (part) => (part.type === "text" ? { ...part, text: await capText(part.text, cap, shell, view) } : part)),
	);
	return { ...result, content };
}

async function capText(text: string, cap: OutputCap | false, shell: Shell, view: (text: string) => string): Promise<string> {
	const { output, pi, status } = splitShellText(text);
	const shown = view(output);
	// With no file to point at, the model sees all Pi kept, with Pi's note that says why.
	if (pi && pi.file === undefined) return `${shown}${pi.note}${status}`;
	// The lines Pi kept are the file's last lines; a view's are not the file's.
	const whole = (body: string) =>
		pi?.file === undefined ? `${body}${status}` : `${body}\n\n${notice(body === output ? pi : undefined, pi.file, shell)}${status}`;
	if (cap === false) return whole(shown);
	const cut = cutTail(shown, cap);
	if (!cut) return whole(shown);
	// A view can take more lines than the output, as a table gives each row its own.
	if (shown !== output && !cutTail(output, cap)) return whole(output);
	const file = pi?.file ?? (await saveOutput(output, shell));
	if (file === undefined) return `${shown}${status}`;
	const total = pi?.total ?? cut.total;
	const lines = shown === output ? { from: total - (cut.total - cut.from), total, partial: cut.partial } : undefined;
	return `${cut.kept}\n\n${notice(lines, file, shell)}${status}`;
}

/**
 * The line after the end of the output that says which of `file`'s lines the model sees, and how to print the lines
 * before them, the whole of a line it sees only the end of included. A view's lines are not the file's, so for a view
 * it names `file` alone.
 */
function notice(lines: FileLines | undefined, file: string, shell: Shell): string {
	const path = file.replaceAll("\\", "/");
	if (!lines) return `[Showing the end of the output, with its JSON as a view. Full output, with the JSON as printed: ${path}]`;
	const shows = `${lines.partial ? "the end of " : ""}${range(lines.from, lines.total)} of ${lines.total}`;
	const last = lines.partial ? lines.from : lines.from - 1;
	return `[Showing ${shows}. ${last === 1 ? "Line 1 is" : `Lines 1-${last} are`} in ${path}: ${PRINT_FIRST[shell](path, last)}]`;
}

const range = (from: number, to: number): string => (from === to ? `line ${from}` : `lines ${from}-${to}`);

/** A path any shell reads as one word, unquoted. A `~` past its start stays itself, as in Windows short names (`RUNNER~1`). */
const PLAIN_PATH = /^[\w./:-][\w./:~-]*$/;

/** A command that prints the first `lines` lines of the file at `path`. */
const PRINT_FIRST: Record<Shell, (path: string, lines: number) => string> = {
	bash: (path, lines) => `sed -n 1,${lines}p ${PLAIN_PATH.test(path) ? path : `'${path.replaceAll("'", `'\\''`)}'`}`,
	powershell: (path, lines) => `Get-Content -LiteralPath ${PLAIN_PATH.test(path) ? path : `'${path.replaceAll("'", "''")}'`} | Select-Object -First ${lines}`,
};

/** Writes `text` where Pi writes its own output files: `pi-<shell>-<random hex>.log` in the temp dir, for the user alone. */
async function saveOutput(text: string, shell: Shell): Promise<string | undefined> {
	const path = join(tmpdir(), `pi-${shell}-${randomBytes(8).toString("hex")}.log`);
	try {
		await writeFile(path, text, { mode: 0o600, flag: "wx" });
		return path;
	} catch {
		return undefined;
	}
}

/**
 * The end of `text` within both limits, its lines `from` to `total`, line `from` only its end when `partial`, or
 * undefined when the text is within both limits.
 */
function cutTail(text: string, cap: OutputCap): (FileLines & { kept: string }) | undefined {
	const tail = truncateTail(text, cap);
	if (!tail.truncated) return undefined;
	return { kept: tail.content, from: tail.totalLines - tail.outputLines + 1, total: tail.totalLines, partial: tail.lastLinePartial };
}
