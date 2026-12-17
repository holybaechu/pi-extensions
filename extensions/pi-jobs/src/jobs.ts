import { spawn, spawnSync } from "node:child_process";
import { createWriteStream, type WriteStream } from "node:fs";
import { join } from "node:path";
import type { Readable } from "node:stream";
import { SHELL_COMMAND_ENV_VAR } from "@earendil-works/pi-coding-agent";
import type { BashSpawn } from "@holybaechu/pi-shell";

export type JobState =
	{ readonly kind: "running" } | { readonly kind: "exited"; readonly code: number | null; readonly signal: string | null; readonly endedAt: number };

/**
 * A shell command running in the background. Its output goes to `log`, and the last lines stay in `recent`. Its exit wakes
 * the agent unless the agent killed it.
 */
export interface Job {
	readonly id: string;
	readonly label: string | undefined;
	readonly command: string;
	readonly log: string;
	readonly pid: number;
	readonly startedAt: number;
	readonly pattern: RegExp | undefined;
	readonly recent: string[];
	state: JobState;
	/** The agent killed it, so its exit wakes nobody. */
	killed: boolean;
}

export interface JobEvents {
	/** Output lines matched the job's pattern. Called at most once per window, with every line matched in it. */
	match(job: Job, lines: string[]): void;
	exit(job: Job): void;
}

export const RECENT_LINES = 20;
const MATCH_WINDOW_MS = 1_000;
const MAX_LINE_CHARS = 2_000;
// After the shell exits, wait this long for output from processes it left holding its stdout before reporting the exit.
const EXIT_OUTPUT_GRACE_MS = 1_000;
const KILL_GRACE_MS = 3_000;

interface Running {
	readonly job: Job;
	readonly out: WriteStream;
	readonly exited: Promise<void>;
	/** stdout and stderr have closed, so no process in the tree still writes to them. */
	closed: boolean;
	matched: string[];
	matchTimer: NodeJS.Timeout | undefined;
}

export class Jobs {
	readonly #jobs = new Map<string, Running>();
	readonly #events: JobEvents;
	#count = 0;

	constructor(events: JobEvents) {
		this.#events = events;
	}

	/** Start `spawn`, which Pi's bash tool would run for `command`. */
	async start(options: { command: string; spawn: BashSpawn; dir: string; label: string | undefined; pattern: RegExp | undefined }): Promise<Job> {
		const { command, spawn: run, dir, label, pattern } = options;
		const { shell } = run;
		const id = `j${++this.#count}`;
		const log = join(dir, `${id}.log`);
		const transport = shell.commandTransport ?? "argv";
		const child = spawn(shell.shell, transport === "argv" ? [...shell.args, run.command] : shell.args, {
			cwd: run.cwd,
			// Its own process group on POSIX, so a kill reaches every process the command starts.
			detached: process.platform !== "win32",
			env: transport === "env" ? { ...run.env, [SHELL_COMMAND_ENV_VAR]: run.command } : run.env,
			stdio: [transport === "stdin" ? "pipe" : "ignore", "pipe", "pipe"],
			windowsHide: true,
		});
		await new Promise<void>((resolve, reject) => {
			child.once("spawn", resolve);
			child.once("error", reject);
		});
		child.on("error", () => {});
		if (transport === "stdin") child.stdin?.on("error", () => {}).end(run.command);
		const job: Job = {
			id,
			label,
			command,
			log,
			pid: child.pid as number,
			startedAt: Date.now(),
			pattern,
			recent: [],
			state: { kind: "running" },
			killed: false,
		};
		const out = createWriteStream(log);
		out.on("error", () => {});
		let resolveExited!: () => void;
		const running: Running = { job, out, exited: new Promise((resolve) => (resolveExited = resolve)), closed: false, matched: [], matchTimer: undefined };
		this.#jobs.set(id, running);

		const finish = (code: number | null, signal: string | null) => {
			if (job.state.kind === "exited") return;
			job.state = { kind: "exited", code, signal, endedAt: Date.now() };
			this.#flushMatches(running);
			resolveExited();
			if (!job.killed) this.#events.exit(job);
		};
		const flushers = [this.#readLines(running, child.stdout as Readable), this.#readLines(running, child.stderr as Readable)];
		child.once("exit", (code, signal) => {
			setTimeout(() => finish(code, signal), EXIT_OUTPUT_GRACE_MS).unref();
		});
		child.once("close", (code, signal) => {
			running.closed = true;
			for (const flush of flushers) flush();
			out.end();
			finish(code, signal);
		});
		return job;
	}

	get(id: string): Job | undefined {
		return this.#jobs.get(id)?.job;
	}

	list(): Job[] {
		return [...this.#jobs.values()].map((running) => running.job);
	}

	/** Kill the job and every process it started, and wait up to a few seconds for it to exit. Its exit wakes nobody. */
	async kill(id: string): Promise<Job | undefined> {
		const running = this.#jobs.get(id);
		if (!running) return undefined;
		const { job } = running;
		job.killed = true;
		running.matched = [];
		clearTimeout(running.matchTimer);
		if (running.closed) return job;
		if (process.platform === "win32") taskkill([job.pid], false);
		else {
			signalGroup(job.pid, "SIGTERM");
			const escalate = setTimeout(() => signalGroup(job.pid, "SIGKILL"), KILL_GRACE_MS);
			void running.exited.then(() => clearTimeout(escalate));
		}
		await Promise.race([running.exited, new Promise((resolve) => setTimeout(resolve, KILL_GRACE_MS * 2).unref())]);
		return job;
	}

	/** Kill every job's process tree at once, for the end of the session, and close the logs so they can be deleted. */
	async killAll(): Promise<void> {
		const all = [...this.#jobs.values()];
		const open = all.filter((running) => !running.closed);
		for (const running of all) {
			running.job.killed = true;
			clearTimeout(running.matchTimer);
		}
		if (process.platform === "win32") {
			if (open.length > 0)
				taskkill(
					open.map((running) => running.job.pid),
					true,
				);
		} else for (const running of open) signalGroup(running.job.pid, "SIGKILL");
		await Promise.all(
			all.map(({ out }) => {
				out.end();
				return out.closed ? undefined : new Promise((resolve) => out.once("close", resolve));
			}),
		);
	}

	#readLines(running: Running, stream: Readable): () => void {
		let partial = "";
		const take = (line: string) => {
			const text = line.endsWith("\r") ? line.slice(0, -1) : line;
			const { job } = running;
			job.recent.push(text.length > MAX_LINE_CHARS ? `${text.slice(0, MAX_LINE_CHARS)}…` : text);
			if (job.recent.length > RECENT_LINES) job.recent.shift();
			if (job.pattern?.test(text) && !job.killed) this.#addMatch(running, text);
		};
		stream.setEncoding("utf8");
		stream.on("data", (chunk: string) => {
			running.out.write(chunk);
			const lines = (partial + chunk).split("\n");
			partial = lines.pop() ?? "";
			// A line that never ends, such as a progress bar redrawn with \r, is cut rather than held forever.
			if (partial.length > MAX_LINE_CHARS * 8) {
				lines.push(partial);
				partial = "";
			}
			for (const line of lines) take(line);
		});
		return () => {
			if (partial !== "") take(partial);
			partial = "";
		};
	}

	#addMatch(running: Running, line: string): void {
		running.matched.push(line.length > MAX_LINE_CHARS ? `${line.slice(0, MAX_LINE_CHARS)}…` : line);
		running.matchTimer ??= setTimeout(() => this.#flushMatches(running), MATCH_WINDOW_MS);
	}

	#flushMatches(running: Running): void {
		clearTimeout(running.matchTimer);
		running.matchTimer = undefined;
		const lines = running.matched;
		running.matched = [];
		if (lines.length > 0 && !running.job.killed) this.#events.match(running.job, lines);
	}
}

function signalGroup(pid: number, signal: NodeJS.Signals): void {
	try {
		process.kill(-pid, signal);
	} catch {
		try {
			process.kill(pid, signal);
		} catch {
			// Already gone.
		}
	}
}

function taskkill(pids: number[], wait: boolean): void {
	const path = join(process.env.SystemRoot ?? "C:\\Windows", "System32", "taskkill.exe");
	const args = ["/F", "/T", ...pids.flatMap((pid) => ["/PID", String(pid)])];
	// At shutdown Pi exits next, which ends the shell and would leave taskkill unable to find its children, so it waits.
	if (wait) spawnSync(path, args, { stdio: "ignore", timeout: 5_000, windowsHide: true });
	else spawn(path, args, { stdio: "ignore", windowsHide: true }).once("error", () => {});
}
