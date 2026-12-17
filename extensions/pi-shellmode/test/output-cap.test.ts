// The output cap: a shell call's text over the line or byte limit reaches the model as its end, as much as fits, then a
// line that says which lines it shows and gives a command that prints the lines before them from a file with the full
// output. The same line stands in for the note Pi's shell tool adds when Pi cut the output. Shellmode caps at Pi's own limits, 2,000
// lines and 50 KB, unless told otherwise.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtemp, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { isAbsolute, join } from "node:path";
import { after, before, describe, test } from "node:test";
import { createBashToolDefinition, createPowerShellToolDefinition, type ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";
import { createShellmodeExtension, type ShellmodeOptions } from "../src/index.ts";
import { capOutput, DEFAULT_OUTPUT_CAP, describeCap, PI_LIMIT, type OutputCap } from "../src/output-cap.ts";
import { describeCwd } from "../src/transport.ts";
import { openSession, type TestSession } from "./session.ts";

/** The line that ends a cut output: the file it names, and the command it gives, if any. */
const NOTICE = /^\[Showing [^\n]*?(?:(?:is|are) in (.+?): ((?:sed|Get-Content) .+)|Full output, with the JSON as printed: (.+))\]$/;

/** What a cut text shows before its notice, the notice, the file and the command it names, and the lines after it. */
function parseCapped(text: string): { kept: string[]; notice: string; path: string; command: string | undefined; after: string[] } {
	const lines = text.split("\n");
	const notices = lines.filter((line) => NOTICE.test(line));
	assert.equal(notices.length, 1, `one notice in:\n${text}`);
	const at = lines.indexOf(notices[0]!);
	assert.equal(lines[at - 1], "", `a blank line before the notice in:\n${text}`);
	const [, path, command, viewPath] = NOTICE.exec(notices[0]!)!;
	return { kept: lines.slice(0, at - 1), notice: notices[0]!, path: (path ?? viewPath)!, command, after: lines.slice(at + 1) };
}

/** `"<from>"` to `"<to>"`, as `seq` prints them. */
function numbers(from: number, to: number): string[] {
	return Array.from({ length: to - from + 1 }, (_, index) => String(from + index));
}

function text(result: { content: readonly ({ type: "text"; text: string } | { type: "image" })[] }): string {
	return result.content.map((part) => (part.type === "text" ? part.text : "")).join("");
}

/** Runs `call` with a temp dir that does not exist, so no file can be saved there. */
function withoutTempDir<T>(call: () => Promise<T>): Promise<T> {
	return withTempDir(join(tmpdir(), "no-such-dir", "deeper"), call);
}

/** Runs `call` with `dir` as the temp dir. */
async function withTempDir<T>(dir: string, call: () => Promise<T>): Promise<T> {
	const saved = { TMPDIR: process.env.TMPDIR, TEMP: process.env.TEMP, TMP: process.env.TMP };
	Object.assign(process.env, { TMPDIR: dir, TEMP: dir, TMP: dir });
	try {
		return await call();
	} finally {
		for (const [key, value] of Object.entries(saved)) {
			if (value === undefined) delete process.env[key];
			else process.env[key] = value;
		}
	}
}

describe("capOutput", () => {
	const cap: OutputCap = { maxLines: 10, maxBytes: 1000 };
	const run = (output: string, rest: { isError?: boolean } = {}) =>
		capOutput(
			async () => ({ content: [{ type: "text", text: output }], details: undefined, structuredContent: { output }, isError: rest.isError }),
			cap,
			"bash",
		);

	test("leaves text within both limits untouched", async () => {
		// Ten lines and 1,000 bytes, a newline after each line, as a shell prints them.
		const output = `${"x".repeat(603)}\n${`${"y".repeat(43)}\n`.repeat(9)}`;
		assert.equal(text(await run(output)), output);
	});

	test("over the line limit: the last 10 lines, and the full output in a file", async () => {
		const output = `${numbers(1, 100).join("\n")}\n`;
		const shown = text(await run(output));
		const capped = parseCapped(shown);
		assert.equal(shown, `${numbers(91, 100).join("\n")}\n\n[Showing lines 91-100 of 100. Lines 1-90 are in ${capped.path}: sed -n 1,90p ${capped.path}]`);
		assert.ok(isAbsolute(capped.path) && !capped.path.includes("\\"), capped.path);
		assert.equal(await readFile(capped.path, "utf8"), output);
		// The notice names no word that would tell the model it is being measured.
		assert.doesNotMatch(capped.notice, /bench|\beval|grader|harness|\bscor(e|ing)\b|judge|rubric|candidate|arena|experiment/i);
	});

	test("over the byte limit: as many whole lines as fit in 1,000 bytes", async () => {
		// Nine lines of 120 bytes: eight lines and their newlines take 967 bytes, nine would take 1,088.
		const lines = "abcdefghi".split("").map((letter) => letter.repeat(120));
		const output = `${lines.join("\n")}\n`;
		const capped = parseCapped(text(await run(output)));
		assert.deepEqual(capped.kept, lines.slice(1));
		assert.equal(capped.notice, `[Showing lines 2-9 of 9. Line 1 is in ${capped.path}: sed -n 1,1p ${capped.path}]`);
		assert.equal(await readFile(capped.path, "utf8"), output);
	});

	test("a line longer than the byte budget shows its last 1,000 bytes", async () => {
		const output = `${"a".repeat(1000)}${"z".repeat(1000)}`;
		const capped = parseCapped(text(await run(output)));
		assert.deepEqual(capped.kept, ["z".repeat(1000)]);
		assert.equal(capped.notice, `[Showing the end of line 1 of 1. Line 1 is in ${capped.path}: sed -n 1,1p ${capped.path}]`);
	});

	test("keeps the error status after the notice, and the exit code and the structured output", async () => {
		const output = `${numbers(1, 100).join("\n")}\n\n\nCommand exited with code 3`;
		const result = await run(output, { isError: true });
		assert.equal(result.isError, true);
		assert.deepEqual(result.structuredContent, { output });
		const capped = parseCapped(text(result));
		assert.deepEqual(capped.kept, numbers(91, 100));
		assert.deepEqual(capped.after, ["", "Command exited with code 3"]);
		assert.equal(await readFile(capped.path, "utf8"), `${numbers(1, 100).join("\n")}\n`);
	});

	test("when Pi cut the output, counts the lines of Pi's file and names it, in place of Pi's note", async () => {
		const piText = `${numbers(1001, 3000).join("\n")}\n\n[Showing lines 1001-3000 of 3000. Full output: C:\\Temp\\pi-bash-0123abcd.log]\n\nCommand exited with code 1`;
		const details = { fullOutputPath: String.raw`C:\Temp\pi-bash-0123abcd.log` };
		const result = await capOutput(async () => ({ content: [{ type: "text", text: piText }], details }), cap, "bash");
		const file = "C:/Temp/pi-bash-0123abcd.log";
		assert.equal(
			text(result),
			`${numbers(2991, 3000).join("\n")}\n\n[Showing lines 2991-3000 of 3000. Lines 1-2990 are in ${file}: sed -n 1,2990p ${file}]\n\nCommand exited with code 1`,
		);
		assert.deepEqual(result.details, details);
	});

	test("when Pi cut the output within the cap, its note becomes the cap's, with the cap off too", async () => {
		const kept = numbers(1001, 1005).join("\n");
		const file = "/tmp/pi-bash-0123abcd.log";
		for (const cut of [false, cap] as const) {
			const piText = (note: string) => capOutput(async () => ({ content: [{ type: "text", text: `${kept}\n\n${note}` }], details: undefined }), cut, "bash");
			const lines = `[Showing lines 1001-1005 of 1005. Lines 1-1000 are in ${file}: sed -n 1,1000p ${file}]`;
			assert.equal(text(await piText(`[Showing lines 1001-1005 of 1005. Full output: ${file}]`)), `${kept}\n\n${lines}`);
			assert.equal(text(await piText(`[Showing lines 1001-1005 of 1005 (50.0KB limit). Full output: ${file}]`)), `${kept}\n\n${lines}`);
		}
		const partial = "z".repeat(500);
		const result = await capOutput(
			async () => ({
				content: [{ type: "text", text: `${partial}\n\n[Showing last 500B of line 7 (line is 58.6KB). Full output: ${file}]` }],
				details: undefined,
			}),
			cap,
			"bash",
		);
		assert.equal(text(result), `${partial}\n\n[Showing the end of line 7 of 7. Lines 1-7 are in ${file}: sed -n 1,7p ${file}]`);
	});

	test("gives the command in the shell's own syntax, with the path quoted where it must be", async () => {
		const output = `${numbers(1, 100).join("\n")}\n`;
		const powershell = await capOutput(async () => ({ content: [{ type: "text", text: output }], details: undefined }), cap, "powershell");
		const capped = parseCapped(text(powershell));
		assert.equal(capped.command, `Get-Content -LiteralPath ${capped.path} | Select-Object -First 90`);
		assert.match(capped.path, /\/pi-powershell-[0-9a-f]{16}\.log$/);
		const odd = await mkdtemp(join(tmpdir(), "it's a dir "));
		const quoted = parseCapped(
			text(await withTempDir(odd, () => capOutput(async () => ({ content: [{ type: "text", text: output }], details: undefined }), cap, "bash"))),
		);
		assert.equal(quoted.command, `sed -n 1,90p '${quoted.path.replaceAll("'", "'\\''")}'`);
		assert.equal(execFileSync("bash", ["-c", quoted.command!], { encoding: "utf8" }), `${numbers(1, 90).join("\n")}\n`);
		const ps = parseCapped(
			text(await withTempDir(odd, () => capOutput(async () => ({ content: [{ type: "text", text: output }], details: undefined }), cap, "powershell"))),
		);
		assert.equal(ps.command, `Get-Content -LiteralPath '${ps.path.replaceAll("'", "''")}' | Select-Object -First 90`);
		const short = await mkdtemp(join(tmpdir(), "RUNNER~1-"));
		const plain = parseCapped(
			text(await withTempDir(short, () => capOutput(async () => ({ content: [{ type: "text", text: output }], details: undefined }), cap, "bash"))),
		);
		assert.equal(plain.command, `sed -n 1,90p ${plain.path}`);
		assert.equal(execFileSync("bash", ["-c", plain.command!], { encoding: "utf8" }), `${numbers(1, 90).join("\n")}\n`);
	});

	test("caps a thrown error's message, and rethrows a short one as it is", async () => {
		const long = new Error(`${numbers(1, 100).join("\n")}\n\nCommand timed out after 1 seconds`);
		await assert.rejects(
			capOutput(async () => Promise.reject(long), cap, "bash"),
			(error: Error) => parseCapped(error.message).after.at(-1) === "Command timed out after 1 seconds" && error !== long,
		);
		const short = new Error("Command aborted");
		await assert.rejects(
			capOutput(async () => Promise.reject(short), cap, "bash"),
			(error) => error === short,
		);
	});

	test("rethrows an error Pi cut as it is when Pi could not save the full output", async () => {
		const piTruncated = new Error(
			`${numbers(1001, 3000).join("\n")}\n\n[Showing lines 1001-3000 of 3000. Could not save the full output: ENOSPC: no space left on device]\n\nCommand aborted`,
		);
		await assert.rejects(
			capOutput(async () => Promise.reject(piTruncated), cap, "bash"),
			(error) => error === piTruncated,
		);
	});

	test("leaves a result Pi cut whole when Pi could not save the full output", async () => {
		const output = `${numbers(1001, 3000).join("\n")}\n\n[Showing lines 1001-3000 of 3000. Could not save the full output: ENOSPC: no space left on device]`;
		assert.equal(text(await run(output)), output);
	});

	test("leaves the text whole when it cannot save the full output", async () => {
		const output = `${numbers(1, 100).join("\n")}\n`;
		assert.equal(text(await withoutTempDir(() => run(output))), output);
	});
});

describe("capOutput with a view", () => {
	const cap: OutputCap = { maxLines: 10, maxBytes: 1000 };
	/** A view that puts each comma-separated item on a line of its own, as a table puts each row. */
	const view = (output: string) => output.replaceAll(",", "\n");
	const run = (output: string) => capOutput(async () => ({ content: [{ type: "text", text: output }], details: undefined }), cap, "bash", view);

	test("shows the view when it is within the cap", async () => {
		assert.equal(text(await run("a,b,c\n")), "a\nb\nc\n");
	});

	test("shows the text itself when only it is within the cap", async () => {
		const output = `${numbers(1, 30).join(",")}\n`;
		assert.equal(text(await run(output)), output);
		const message = `${output}\n\nCommand timed out after 1 seconds`;
		await assert.rejects(
			capOutput(async () => Promise.reject(new Error(message)), cap, "bash", view),
			(error: Error) => error.message === message,
		);
	});

	test("shows the end of the view when both are over the cap, with a notice that names a file holding the text itself", async () => {
		const output = `${numbers(1, 300).join(",")}\n`;
		const capped = parseCapped(text(await run(output)));
		assert.deepEqual(capped.kept, numbers(291, 300));
		assert.equal(capped.notice, `[Showing the end of the output, with its JSON as a view. Full output, with the JSON as printed: ${capped.path}]`);
		assert.equal(await readFile(capped.path, "utf8"), output);
		const piText = `${numbers(1001, 3000).join(",")}\n\n[Showing lines 1-1 of 1. Full output: /tmp/pi-bash-0123abcd.log]`;
		assert.equal(parseCapped(text(await run(piText))).path, "/tmp/pi-bash-0123abcd.log");
	});

	test("names Pi's file without lines when Pi cut the output and the view of what it kept fits", async () => {
		const shown = text(await run("a,b\n\n[Showing lines 1001-3000 of 3000. Full output: /tmp/pi-bash-0123abcd.log]"));
		assert.equal(shown, "a\nb\n\n[Showing the end of the output, with its JSON as a view. Full output, with the JSON as printed: /tmp/pi-bash-0123abcd.log]");
	});

	test("shows the whole view when the cap is off, or when Pi cut the output and could not save it", async () => {
		const output = `${numbers(1, 300).join(",")}\n`;
		const off = await capOutput(async () => ({ content: [{ type: "text", text: output }], details: undefined }), false, "bash", view);
		assert.equal(text(off), view(output));
		const note = "\n\n[Showing lines 1-1 of 1. Could not save the full output: ENOSPC: no space left on device]";
		assert.equal(text(await run(`${output}${note}`)), `${view(output)}${note}`);
	});

	test("shows the whole view of a thrown error whose output Pi cut and could not save", async () => {
		const message = `${numbers(1001, 3000).join(",")}\n\n[Showing lines 1001-3000 of 3000. Could not save the full output: ENOSPC: no space left on device]\n\nCommand aborted`;
		await assert.rejects(
			capOutput(async () => Promise.reject(new Error(message)), cap, "bash", view),
			(error: Error) => error.message === view(message),
		);
	});

	test("shows the whole view when both are over the cap and it cannot save the full output", async () => {
		const output = `${numbers(1, 300).join(",")}\n`;
		assert.equal(text(await withoutTempDir(() => run(output))), view(output));
	});
});

describe("the default cap through bash", () => {
	let testSession: TestSession;

	before(async () => {
		testSession = await openSession({ extensionFactories: [createShellmodeExtension()], tools: ["bash", "edit", "write"] });
	});

	after(async () => {
		await testSession?.dispose();
	});

	test("leaves output within Pi's limits untouched", async () => {
		const { output, isError } = await testSession.bash("seq 1 2000");
		assert.equal(isError, false, output);
		assert.equal(output, `${numbers(1, 2000).join("\n")}\n`);
	});

	test("over Pi's limits: the last 2,000 lines, and Pi's file with all of them", async () => {
		const { output, isError } = await testSession.bash("seq 1 3000");
		assert.equal(isError, false, output);
		const capped = parseCapped(output);
		assert.equal(
			output,
			`${numbers(1001, 3000).join("\n")}\n\n[Showing lines 1001-3000 of 3000. Lines 1-1000 are in ${capped.path}: sed -n 1,1000p ${capped.path}]`,
		);
		assert.equal(await readFile(capped.path, "utf8"), `${numbers(1, 3000).join("\n")}\n`);
		assert.equal((await testSession.bash(capped.command!)).output, `${numbers(1, 1000).join("\n")}\n`);
	});

	test("a failing command stays an error with its exit code", async () => {
		const { output, isError } = await testSession.bash("seq 1 3000; exit 3");
		assert.equal(isError, true, output);
		assert.deepEqual(parseCapped(output).after, ["", "Command exited with code 3"]);
	});
});

describe("the note Pi's bash tool adds after output it cut, which the cap's line stands in for", () => {
	/** Pi's own bash tool, without Shellmode: its text, the file it saved, and the text the model gets through the cap. */
	async function piBash(command: string): Promise<{ shown: string; file: string; capped: string }> {
		const bash = createBashToolDefinition(tmpdir());
		const run = () => bash.execute("pin", { command }, undefined, undefined, undefined as never);
		const result = await run();
		const file = result.details?.fullOutputPath;
		assert.ok(file, text(result).slice(-300));
		return { shown: text(result), file, capped: text(await capOutput(run, DEFAULT_OUTPUT_CAP, "bash")) };
	}

	test("over the line limit", async () => {
		const { shown, file, capped } = await piBash("seq 1 3000");
		assert.ok(shown.endsWith(`\n3000\n\n[Showing lines 1001-3000 of 3000. Full output: ${file}]`), shown.slice(-300));
		assert.match(capped, /\n3000\n\n\[Showing lines 1001-3000 of 3000\. Lines 1-1000 are in [^\n]+: sed -n 1,1000p [^\n]+\]$/);
	});

	test("over the byte limit", async () => {
		const { shown, file, capped } = await piBash(`for i in $(seq 1 1000); do printf '%099d\\n' "$i"; done`);
		assert.ok(shown.endsWith(`\n\n[Showing lines 489-1000 of 1000 (50.0KB limit). Full output: ${file}]`), shown.slice(-300));
		assert.match(capped, /\n\n\[Showing lines 489-1000 of 1000\. Lines 1-488 are in [^\n]+: sed -n 1,488p [^\n]+\]$/);
	});

	test("over the byte limit in one line", async () => {
		const { shown, file, capped } = await piBash(`printf 'x\\n'; head -c 60000 /dev/zero | tr '\\0' a`);
		assert.ok(shown.endsWith(`\n\n[Showing last 50.0KB of line 2 (line is 58.6KB). Full output: ${file}]`), shown.slice(-300));
		assert.match(capped, /\n\n\[Showing the end of line 2 of 2\. Lines 1-2 are in [^\n]+: sed -n 1,2p [^\n]+\]$/);
	});
});

describe("a smaller cap through bash", () => {
	let testSession: TestSession;

	before(async () => {
		testSession = await openSession({
			extensionFactories: [createShellmodeExtension({ outputCap: { maxLines: 256, maxBytes: 10_240 } })],
			tools: ["bash", "edit", "write"],
		});
	});

	after(async () => {
		await testSession?.dispose();
	});

	test("over the line limit: the last 256 lines, and the full output in a file", async () => {
		const { output, isError } = await testSession.bash("seq 1 1000");
		assert.equal(isError, false, output);
		const capped = parseCapped(output);
		assert.deepEqual(capped.kept, numbers(745, 1000));
		assert.match(capped.notice, /^\[Showing lines 745-1000 of 1000\. /);
		assert.ok(isAbsolute(capped.path) && !capped.path.includes("\\"), capped.path);
		assert.equal(await readFile(capped.path, "utf8"), `${numbers(1, 1000).join("\n")}\n`);
	});

	test("over the byte limit: as many 100-byte lines as fit in 10,240 bytes", async () => {
		const { output, isError } = await testSession.bash(`for i in $(seq 1 200); do printf '%099d\\n' "$i"; done`);
		assert.equal(isError, false, output);
		const lines = numbers(1, 200).map((number) => number.padStart(99, "0"));
		const capped = parseCapped(output);
		assert.deepEqual(capped.kept, lines.slice(98));
		assert.match(capped.notice, /^\[Showing lines 99-200 of 200\. /);
		assert.equal(await readFile(capped.path, "utf8"), `${lines.join("\n")}\n`);
	});

	test("a failing command stays an error with its exit code", async () => {
		const { output, isError } = await testSession.bash("seq 1 1000; exit 3");
		assert.equal(isError, true, output);
		const capped = parseCapped(output);
		assert.deepEqual(capped.after, ["", "Command exited with code 3"]);
		assert.equal(await readFile(capped.path, "utf8"), `${numbers(1, 1000).join("\n")}\n`);
	});

	test("when Pi cut the output, the notice counts the lines of the file Pi saved, in place of Pi's note", async () => {
		const { output, isError } = await testSession.bash("seq 1 3000");
		assert.equal(isError, false, output);
		const capped = parseCapped(output);
		assert.deepEqual(capped.kept, numbers(2745, 3000));
		assert.match(capped.notice, /^\[Showing lines 2745-3000 of 3000\. Lines 1-2744 are in /);
		assert.equal(capped.command, `sed -n 1,2744p ${capped.path}`);
		assert.equal(await readFile(capped.path, "utf8"), `${numbers(1, 3000).join("\n")}\n`);
	});

	test("when Pi cut the output of a command that timed out, the notice names the file Pi saved", async () => {
		const { output, isError } = await testSession.call("bash", { command: "seq 1 3000; sleep 60", timeout: 3 });
		assert.equal(isError, true, output);
		const capped = parseCapped(output);
		assert.match(capped.notice, /^\[Showing lines 2745-3000 of 3000\. /);
		assert.deepEqual(capped.after, ["", "Command timed out after 3 seconds"]);
		assert.equal(await readFile(capped.path, "utf8"), `${numbers(1, 3000).join("\n")}\n`);
	});
});

describe("outputCap: false", () => {
	let testSession: TestSession;

	before(async () => {
		testSession = await openSession({ extensionFactories: [createShellmodeExtension({ outputCap: false })], tools: ["bash", "edit", "write"] });
	});

	after(async () => {
		await testSession?.dispose();
	});

	test("long output reaches the model whole", async () => {
		const { output, isError } = await testSession.bash("seq 1 1000");
		assert.equal(isError, false, output);
		assert.equal(output, `${numbers(1, 1000).join("\n")}\n`);
	});
});

describe("the default cap through powershell", { skip: process.platform !== "win32" && "the powershell tool is Windows only" }, () => {
	let testSession: TestSession;
	const powershell = (command: string) => testSession.run("powershell", command);
	const withoutCr = (lines: readonly string[]) => lines.map((line) => line.replace(/\r$/, ""));

	before(async () => {
		testSession = await openSession({ extensionFactories: [createShellmodeExtension()], tools: ["+powershell", "-bash"] });
	});

	after(async () => {
		await testSession?.dispose();
	});

	test("over Pi's limits: the last 2,000 lines, and Pi's file with all of them", async () => {
		const { output, isError } = await powershell("1..3000");
		assert.equal(isError, false, output);
		const capped = parseCapped(output);
		assert.deepEqual(withoutCr(capped.kept), numbers(1001, 3000));
		assert.equal(capped.command, `Get-Content -LiteralPath ${capped.path} | Select-Object -First 1000`);
		assert.deepEqual(withoutCr((await powershell(capped.command!)).output.trimEnd().split("\n")), numbers(1, 1000));
	});

	test("a failing command stays an error with its exit code", async () => {
		const { output, isError } = await powershell("1..3000; exit 3");
		assert.equal(isError, true, output);
		assert.match(parseCapped(output).after.join("\n"), /exited with code 3$/);
	});

	test("leaves output within both limits untouched", async () => {
		const { output, isError } = await powershell("1..2000");
		assert.equal(isError, false, output);
		assert.deepEqual(withoutCr(output.trimEnd().split("\n")), numbers(1, 2000));
		assert.doesNotMatch(output, /Showing/);
	});
});

describe("the shell description", () => {
	const capped = (lines: number, size: string) => `Output over ${lines} lines or ${size} keeps its end and names a temp file with the full output.`;

	async function bashDescription(options: ShellmodeOptions, ...extensions: ((api: ExtensionAPI) => void)[]): Promise<string> {
		const testSession = await openSession({ extensionFactories: [createShellmodeExtension(options), ...extensions] });
		try {
			return (await testSession.declarations()).get("bash")?.description ?? "";
		} finally {
			await testSession.dispose();
		}
	}

	/** Pi's bash description, naming the directory as `<cwd>` as Shellmode does. */
	const piDescription = () => describeCwd(createBashToolDefinition(process.cwd()).description, "<cwd>");
	/** The description before its Shellmode section, which lists Pi's read in every session. */
	const ownPart = async (...args: Parameters<typeof bashDescription>) => (await bashDescription(...args)).split("\n\n", 1)[0];

	test("Pi's shell tools still state the limit the cap rewrites", () => {
		assert.ok(createBashToolDefinition(process.cwd()).description.includes(PI_LIMIT));
		assert.ok(createPowerShellToolDefinition(process.cwd()).description.includes(PI_LIMIT));
	});

	test("keeps Pi's limit with the default cap, which is Pi's, when the command lists tools", async () => {
		const probe = (api: ExtensionAPI) =>
			api.registerTool({
				name: "probe",
				label: "probe",
				description: "Probe something.",
				parameters: Type.Object({}),
				execute: async () => ({ content: [{ type: "text", text: "probed" }], details: undefined }),
			});
		const description = await bashDescription({}, probe);
		assert.match(description, /\n\nIn this shell, `shellmode` runs Pi tools/);
		assert.ok(description.includes(` ${PI_LIMIT} `), description);
	});

	test("keeps Pi's description with the default cap when the command lists Pi's read alone", async () => {
		assert.equal(await ownPart({}), piDescription());
	});

	test("states a smaller cap in its own values", async () => {
		const description = await ownPart({ outputCap: { maxLines: 256, maxBytes: 10_240 } });
		assert.equal(description, piDescription().replace(PI_LIMIT, capped(256, "10KB")));
		const bytes = await bashDescription({ outputCap: { maxLines: 40, maxBytes: 3000 } });
		assert.ok(bytes.includes(capped(40, "3000 bytes")), bytes);
	});

	test("states Pi's limit where the cap's is looser, because Pi cuts first", async () => {
		const description = await bashDescription({ outputCap: { maxLines: 5000, maxBytes: 20_480 } });
		assert.ok(description.includes(capped(2000, "20KB")), description);
		const bytes = await bashDescription({ outputCap: { maxLines: 100, maxBytes: 102_400 } });
		assert.ok(bytes.includes(capped(100, "50KB")), bytes);
	});

	test("leaves a description that words the limit otherwise", () => {
		assert.equal(describeCap("Runs a command.", { maxLines: 10, maxBytes: 1000 }), "Runs a command.");
	});

	test("keeps Pi's limit with a cap no tighter than Pi's", async () => {
		const pis = piDescription();
		assert.equal(await ownPart({ outputCap: { maxLines: 5000, maxBytes: 1_048_576 } }), pis);
	});

	test("keeps Pi's limit with the cap off", async () => {
		assert.equal(await ownPart({ outputCap: false }), piDescription());
	});
});
