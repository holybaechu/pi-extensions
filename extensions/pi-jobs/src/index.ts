import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { bashSpawn } from "@holybaechu/pi-shell";
import { Type } from "typebox";
import { formatDuration, parseDuration } from "./duration.ts";
import { HerdrStatus } from "./herdr.ts";
import { type Job, Jobs, RECENT_LINES } from "./jobs.ts";
import { type Fire, type Schedule, type Wake, Wakes } from "./wakes.ts";

const MESSAGE_TYPE = "pi-jobs";
// A slash command takes a moment to start its run, or may start none, so the next delivery waits this long for it.
const DELIVERY_SETTLE_MS = 300;
const RETRY_MS = 250;
const ENDED_BY_RELOAD = Symbol.for("@holybaechu/pi-jobs/ended-by-reload");

/** A job's output match or exit, waiting for the session to go idle. */
interface Notice {
	readonly job: Job;
	readonly kind: "match" | "exit";
	readonly text: string;
}

type Handoff = Map<string, string>;

export default function jobs(pi: ExtensionAPI): void {
	let ctx: ExtensionContext | undefined;
	let logDir: Promise<string> | undefined;
	let notices: Notice[] = [];
	let deliveredAt: number | undefined;
	let retry: NodeJS.Timeout | undefined;

	const wakes = new Wakes(() => drain());
	const background = new Jobs({
		match: (job, lines) => queue({ job, kind: "match", text: matchText(job, lines) }),
		exit: (job) => queue({ job, kind: "exit", text: exitText(job) }),
	});
	const herdr = HerdrStatus.fromEnv(process.env, (args) => pi.exec(process.env.HERDR_BIN_PATH || "herdr", args, { timeout: 5_000 }));

	function showPending(): Promise<void> | undefined {
		const jobs = background.list().filter((job) => job.state.kind === "running").length;
		return herdr?.show({ jobs, wakes: wakes.list().length });
	}

	function queue(notice: Notice): void {
		notices.push(notice);
		drain();
	}

	/** Deliver the next pending notice batch or wake fire, if the session is idle and took the last delivery. */
	function drain(): void {
		void showPending();
		clearTimeout(retry);
		retry = undefined;
		if (!ctx || (notices.length === 0 && !wakes.hasDue())) return;
		const settling = deliveredAt !== undefined && Date.now() - deliveredAt < DELIVERY_SETTLE_MS;
		if (settling || !ctx.isIdle() || ctx.hasPendingMessages()) {
			// agent_settled drains after a run. This covers what ends without one, such as a compaction or a command.
			retry = setTimeout(drain, RETRY_MS);
			retry.unref();
			return;
		}
		deliveredAt = Date.now();
		if (notices.length > 0) {
			const text = notices.map((notice) => notice.text).join("\n\n");
			notices = [];
			pi.sendMessage({ customType: MESSAGE_TYPE, content: text, display: true }, { triggerTurn: true });
			return;
		}
		const fire = wakes.takeDue();
		if (fire) deliver(fire);
		void showPending();
	}

	function deliver(fire: Fire): void {
		const { prompt } = fire.wake;
		const name = /^\/(\S+)/.exec(prompt)?.[1];
		if (name !== undefined && pi.getCommands().some((command) => command.name === name)) {
			// Pi runs a command only for a user message that starts with it, so the prompt goes unchanged in a message of its
			// own, and the marker goes in the message before it.
			pi.sendMessage(
				{ customType: MESSAGE_TYPE, content: `${wakeHeader(fire)} It runs ${prompt} as if the user typed it.`, display: true },
				{ triggerTurn: false },
			);
			pi.sendUserMessage(prompt, { expandPromptTemplates: true, deliverAs: "followUp" });
		} else {
			const content = `${wakeHeader(fire)} You scheduled this prompt earlier. It is not a new message from the user.\n\n${prompt}`;
			pi.sendMessage({ customType: MESSAGE_TYPE, content, display: true }, { triggerTurn: true });
		}
	}

	/** The agent saw the job's exit, so a pending exit wake for it goes. */
	function consumeExit(job: Job): void {
		notices = notices.filter((notice) => notice.job !== job || notice.kind !== "exit");
	}

	function refusal(context: ExtensionContext, what: string): string | undefined {
		if (context.mode === "print" || context.mode === "json") {
			return `Cannot ${what} in ${context.mode} mode. Pi exits when this run ends, so nothing could wake you later.`;
		}
		if (process.env.PI_SUBAGENT_CHILD === "1") return `Cannot ${what} in a child agent. Its parent ends it when its run ends, so nothing could wake you later.`;
		return undefined;
	}

	function list(seenBy: "agent" | "user"): string {
		const lines: string[] = [];
		const allWakes = wakes.list();
		const allJobs = background.list();
		if (allWakes.length > 0) lines.push("Wakes:", ...allWakes.map((wake) => `  ${wakeLine(wake)}`));
		if (allJobs.length > 0) lines.push("Jobs:", ...allJobs.map((job) => `  ${jobLine(job)}`));
		if (seenBy === "agent") for (const job of allJobs) consumeExit(job);
		return lines.length === 0 ? "No wakes or background jobs in this session." : lines.join("\n");
	}

	function detail(id: string): string {
		const wake = wakes.get(id);
		if (wake) return `${wakeLine(wake)}\nPrompt:\n${wake.prompt}`;
		const job = background.get(id);
		if (!job) throw new Error(unknownId(id));
		consumeExit(job);
		const tail = job.recent.length === 0 ? "No output yet." : `Last ${job.recent.length} lines:\n${job.recent.join("\n")}`;
		return `${jobLine(job)}\nCommand: ${job.command}\nLog: ${job.log}\n${tail}`;
	}

	async function cancel(id: string): Promise<string> {
		const wake = wakes.cancel(id);
		void showPending();
		if (wake) return `Cancelled wake ${id}. It will not fire again.`;
		const job = background.get(id);
		if (!job) throw new Error(unknownId(id));
		if (job.state.kind === "exited" && !job.killed) {
			consumeExit(job);
			return `Job ${id} had already exited ${exitStatus(job)}.`;
		}
		notices = notices.filter((notice) => notice.job !== job);
		await background.kill(id);
		void showPending();
		return job.state.kind === "exited"
			? `Killed job ${id} and the processes it started. Its exit will not wake you.`
			: `Sent job ${id} a kill, but it has not exited yet. Its exit will not wake you.`;
	}

	function unknownId(id: string): string {
		const known = [...wakes.list(), ...background.list()].map((item) => item.id);
		return `No wake or job ${id} in this session.${known.length === 0 ? "" : ` Known ids: ${known.join(", ")}.`}`;
	}

	pi.registerTool({
		name: "schedule_wake",
		label: "Schedule wake",
		description: [
			"Send a prompt back to this session later: every `every` until cancelled or `max_fires` is reached, or once after `delay`. The first recurring fire comes one full interval from now unless `fire_now` is set.",
			"A wake arrives only while the session is idle, never mid-turn. Fires that come due during a turn wait for it to end, and ticks a recurring wake misses meanwhile fold into one fire.",
			"A prompt that starts with a slash command (an extension command, prompt template or /skill:name) is delivered unchanged as typed input, so the command runs as if the user typed it. Text after the command becomes its arguments, so name the wake with `label`, not in the prompt. An extension command gives you no turn, so a one-shot wake that runs one cannot be re-armed: repeat it with `every`. Any other prompt arrives as a message marked as this wake.",
			"Durations look like 30s, 5m, 1h30m or 1d. Wakes belong to this session and end when it ends, including on /reload. Returns the wake id for list_jobs and cancel_job.",
		].join(" "),
		promptSnippet: "Schedule a prompt or slash command to come back to this session on an interval or after a delay",
		parameters: Type.Object({
			prompt: Type.String({ description: "What to send back. A prompt such as /review src/ runs as that slash command." }),
			delay: Type.Optional(Type.String({ description: "Fire once after this long, such as 90s or 10m. Give delay or every, not both." })),
			every: Type.Optional(Type.String({ description: "Fire repeatedly at this interval, such as 5m or 1h." })),
			max_fires: Type.Optional(Type.Integer({ minimum: 1, description: "With every: stop after this many fires." })),
			fire_now: Type.Optional(Type.Boolean({ description: "With every: also fire once as soon as this turn ends." })),
			label: Type.Optional(
				Type.String({
					description:
						"A name for the wake, such as the loop it belongs to and its cadence. Shown in listings and in the wake marker, never added to the prompt.",
				}),
			),
		}),
		async execute(_toolCallId, params, _signal, _onUpdate, context) {
			const refused = refusal(context, "schedule a wake");
			if (refused) throw new Error(refused);
			const schedule = parseSchedule(params);
			if (params.prompt.trim() === "") throw new Error("prompt is empty.");
			const wake = wakes.add(params.prompt, params.label?.trim() || undefined, schedule, params.fire_now === true);
			void showPending();
			return { content: [{ type: "text", text: `Scheduled ${wakeLine(wake)}` }], details: { id: wake.id } };
		},
	});

	pi.registerTool({
		name: "start_job",
		label: "Start job",
		description: [
			"Run a shell command in the background, in the same shell as the bash tool, with stdout and stderr logged to a file. It returns at once with the job id.",
			`When the command exits you are woken with its exit code and last ${RECENT_LINES} lines. With notify_pattern, output lines that match it also wake you: matches are collected for one second, and each wake shows the matching lines.`,
			"Wakes arrive only while the session is idle. Killing the job with cancel_job, or seeing its exit in list_jobs, cancels its exit wake. Jobs end with the session, including on /reload.",
		].join(" "),
		promptSnippet: "Run a shell command in the background and get woken when it exits or prints a matching line",
		parameters: Type.Object({
			command: Type.String({ description: "The shell command to run." }),
			notify_pattern: Type.Optional(Type.String({ description: "A JavaScript regular expression. Each output line that matches it wakes you." })),
			label: Type.Optional(Type.String({ description: "A short name shown in listings and wakes." })),
		}),
		async execute(_toolCallId, params, _signal, _onUpdate, context) {
			const refused = refusal(context, "start a background job");
			if (refused) throw new Error(refused);
			const pattern = parsePattern(params.notify_pattern);
			logDir ??= mkdtemp(join(tmpdir(), "pi-jobs-"));
			const job = await background.start({
				command: params.command,
				spawn: await bashSpawn(pi.getSettings(), params.command, context),
				dir: await logDir,
				label: params.label?.trim() || undefined,
				pattern,
			});
			void showPending();
			return {
				content: [{ type: "text", text: `Started job ${named(job)}, pid ${job.pid}: ${job.command}\nLog: ${job.log}` }],
				details: { id: job.id, pid: job.pid, log: job.log },
			};
		},
	});

	pi.registerTool({
		name: "list_jobs",
		label: "List jobs",
		description: `List this session's wakes and background jobs. With an id, show that one in full: a wake's prompt, or a job's command, log path and last ${RECENT_LINES} output lines. A job's exit shown here no longer wakes you.`,
		promptSnippet: "List this session's scheduled wakes and background jobs, or show one job's output tail",
		parameters: Type.Object({ id: Type.Optional(Type.String({ description: "A wake id (w1) or job id (j1)." })) }),
		async execute(_toolCallId, params) {
			const text = params.id === undefined ? list("agent") : detail(params.id.trim());
			return { content: [{ type: "text", text }], details: {} };
		},
	});

	pi.registerTool({
		name: "cancel_job",
		label: "Cancel job",
		description: "Cancel a scheduled wake, or kill a background job together with every process it started. A killed job's exit does not wake you.",
		promptSnippet: "Cancel a scheduled wake or kill a background job and its processes",
		parameters: Type.Object({ id: Type.String({ description: "A wake id (w1) or job id (j1)." }) }),
		async execute(_toolCallId, params) {
			return { content: [{ type: "text", text: await cancel(params.id.trim()) }], details: {} };
		},
	});

	pi.registerCommand("jobs", {
		description: "List this session's wakes and background jobs, or cancel one with /jobs cancel <id>",
		handler: async (args, context) => {
			const [action, id] = args.trim().split(/\s+/);
			if (action === "cancel" && id) {
				try {
					context.ui.notify(await cancel(id), "info");
				} catch (error) {
					context.ui.notify((error as Error).message, "error");
				}
				return;
			}
			context.ui.notify(list("user"), "info");
		},
	});

	pi.on("session_start", (event, context) => {
		ctx = context;
		if (event.reason !== "reload") return;
		const handoff = reloadHandoff();
		const key = context.sessionManager.getSessionId();
		const ended = handoff.get(key);
		handoff.delete(key);
		if (ended) pi.sendMessage({ customType: MESSAGE_TYPE, content: ended, display: true }, { triggerTurn: false });
	});

	pi.on("agent_start", () => {
		deliveredAt = undefined;
	});

	pi.on("agent_settled", () => {
		deliveredAt = undefined;
		drain();
	});

	pi.on("session_shutdown", async (event, context) => {
		const live = [
			...wakes.list().map(wakeLine),
			...background
				.list()
				.filter((job) => job.state.kind === "running")
				.map(jobLine),
		];
		if (event.reason === "reload" && live.length > 0) {
			reloadHandoff().set(
				context.sessionManager.getSessionId(),
				`/reload ended these wakes and jobs. Schedule or start again what is still needed.\n${live.map((line) => `  ${line}`).join("\n")}`,
			);
		}
		ctx = undefined;
		clearTimeout(retry);
		notices = [];
		wakes.clear();
		await background.killAll();
		await showPending();
		const dir = logDir;
		logDir = undefined;
		if (dir) await rm(await dir, { recursive: true, force: true, maxRetries: 5 }).catch(() => {});
	});
}

function reloadHandoff(): Handoff {
	const global = globalThis as { [ENDED_BY_RELOAD]?: Handoff };
	global[ENDED_BY_RELOAD] ??= new Map();
	return global[ENDED_BY_RELOAD];
}

function parseSchedule(params: { delay?: string; every?: string; max_fires?: number; fire_now?: boolean }): Schedule {
	const { delay, every } = params;
	if ((delay === undefined) === (every === undefined)) throw new Error("Give exactly one of delay (fire once) or every (fire repeatedly).");
	if (delay !== undefined) {
		if (params.max_fires !== undefined || params.fire_now !== undefined) throw new Error("max_fires and fire_now go with every, not delay.");
		const delayMs = parseDuration(delay);
		if (delayMs === undefined) throw new Error(`delay "${delay}" is not a duration such as 30s, 5m or 1h30m.`);
		return { kind: "once", delayMs };
	}
	const intervalMs = parseDuration(every as string);
	if (intervalMs === undefined || intervalMs === 0) throw new Error(`every "${every}" is not a duration above zero, such as 30s, 5m or 1h30m.`);
	return { kind: "every", intervalMs, maxFires: params.max_fires };
}

function parsePattern(source: string | undefined): RegExp | undefined {
	if (source === undefined || source === "") return undefined;
	try {
		return new RegExp(source);
	} catch (error) {
		throw new Error(`notify_pattern is not a valid regular expression: ${(error as Error).message}`);
	}
}

function named(item: { id: string; label: string | undefined }): string {
	return item.label === undefined ? item.id : `${item.id} "${item.label}"`;
}

function cadence(wake: Wake): string {
	if (wake.schedule.kind === "once") return "once";
	const { intervalMs, maxFires } = wake.schedule;
	return `every ${formatDuration(intervalMs)}${maxFires === undefined ? "" : `, at most ${maxFires} fires`}`;
}

function wakeHeader(fire: Fire): string {
	const { wake, missed, last } = fire;
	const parts = [cadence(wake), `fire ${wake.fires}`];
	if (missed > 0) parts.push(`${missed} missed tick${missed === 1 ? "" : "s"} folded into this one`);
	if (last && wake.schedule.kind === "every") parts.push("its last");
	return `[Wake ${named(wake)}: ${parts.join(", ")}.]`;
}

function wakeLine(wake: Wake): string {
	const when = wake.due ? "due, waiting for the session to go idle" : wake.nextAt === undefined ? "" : `next in ${formatDuration(wake.nextAt - Date.now())}`;
	const fired = wake.fires === 0 ? "" : `, fired ${wake.fires}`;
	const prompt = wake.prompt.split(/\r?\n/)[0] ?? "";
	return `wake ${named(wake)}, ${cadence(wake)}${fired}, ${when}: ${prompt.length > 80 ? `${prompt.slice(0, 79)}…` : prompt}`;
}

function exitStatus(job: Job): string {
	if (job.state.kind !== "exited") return "";
	const how = job.state.signal ? `on signal ${job.state.signal}` : `with code ${job.state.code}`;
	return `${how} after ${formatDuration(job.state.endedAt - job.startedAt)}`;
}

function jobLine(job: Job): string {
	const state =
		job.state.kind === "running"
			? `running for ${formatDuration(Date.now() - job.startedAt)}`
			: `${job.killed ? "killed, exited" : "exited"} ${exitStatus(job)}`;
	const command = job.command.length > 80 ? `${job.command.slice(0, 79)}…` : job.command;
	return `job ${named(job)}, pid ${job.pid}, ${state}: ${command}`;
}

function matchText(job: Job, lines: string[]): string {
	const shown = lines.slice(-RECENT_LINES);
	const more = lines.length - shown.length;
	return `[Job ${named(job)} printed ${lines.length} line${lines.length === 1 ? "" : "s"} matching /${job.pattern?.source}/${more > 0 ? `, the last ${shown.length} shown` : ""}. Log: ${job.log}]\n${shown.join("\n")}`;
}

function exitText(job: Job): string {
	const tail = job.recent.length === 0 ? "It printed nothing." : `Last ${job.recent.length} lines:\n${job.recent.join("\n")}`;
	return `[Job ${named(job)} exited ${exitStatus(job)}: ${job.command}. Log: ${job.log}]\n${tail}`;
}
