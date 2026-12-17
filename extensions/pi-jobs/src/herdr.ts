/** What pi-jobs has pending, as Herdr shows it. */
export interface Pending {
	readonly jobs: number;
	readonly wakes: number;
}

export type RunHerdr = (args: string[]) => Promise<unknown>;

const SOURCE = "pi-jobs";
const TOKEN = "jobs";
// The token expires on its own if Pi dies without clearing it, so a live session refreshes it well within this.
const TTL_MS = 120_000;
const REFRESH_MS = 45_000;

// Herdr ignores a report whose seq is not above the last one from the same source, and a new process after /reload keeps
// counting up from the clock.
let seq = 0;
function nextSeq(): number {
	seq = Math.max(seq + 1, Date.now() * 1000);
	return seq;
}

export function pendingText({ jobs, wakes }: Pending): string {
	const parts: string[] = [];
	if (jobs > 0) parts.push(`⚙ ${jobs} job${jobs === 1 ? "" : "s"}`);
	if (wakes > 0) parts.push(`⏰ ${wakes} wake${wakes === 1 ? "" : "s"}`);
	return parts.join(" · ");
}

/** Shows what is pending as the `jobs` token of the Herdr pane Pi runs in, for Herdr's Agent sidebar to render as `$jobs`. */
export class HerdrStatus {
	readonly #pane: string;
	readonly #run: RunHerdr;
	#text = "";
	#refresh: NodeJS.Timeout | undefined;

	constructor(pane: string, run: RunHerdr) {
		this.#pane = pane;
		this.#run = run;
	}

	/** The status for the pane Pi runs in, or undefined outside Herdr. */
	static fromEnv(env: NodeJS.ProcessEnv, run: RunHerdr): HerdrStatus | undefined {
		const pane = env.HERDR_PANE_ID;
		return env.HERDR_ENV === "1" && pane ? new HerdrStatus(pane, run) : undefined;
	}

	/** Report what is pending, if it changed. Herdr is best effort, so a failed report is dropped. */
	async show(pending: Pending): Promise<void> {
		const text = pendingText(pending);
		if (text === this.#text) return;
		this.#text = text;
		if (text === "") {
			clearInterval(this.#refresh);
			this.#refresh = undefined;
		} else if (!this.#refresh) {
			this.#refresh = setInterval(() => void this.#report(), REFRESH_MS);
			this.#refresh.unref();
		}
		await this.#report();
	}

	async #report(): Promise<void> {
		const token = this.#text === "" ? ["--clear-token", TOKEN] : ["--token", `${TOKEN}=${this.#text}`, "--ttl-ms", String(TTL_MS)];
		await this.#run(["pane", "report-metadata", this.#pane, "--source", SOURCE, ...token, "--seq", String(nextSeq())]).catch(() => {});
	}
}
