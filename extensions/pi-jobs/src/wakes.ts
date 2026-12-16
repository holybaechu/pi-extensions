/** How a wake repeats: once after a delay, or on a fixed interval until it is cancelled or has fired `maxFires` times. */
export type Schedule =
	{ readonly kind: "once"; readonly delayMs: number } | { readonly kind: "every"; readonly intervalMs: number; readonly maxFires: number | undefined };

/**
 * A prompt that comes back to the session later. Armed, it waits for `nextAt`. Due, it waits for the session to go idle,
 * and ticks that pass meanwhile count as `missed` instead of queueing more fires.
 */
export interface Wake {
	readonly id: string;
	readonly label: string | undefined;
	readonly prompt: string;
	readonly schedule: Schedule;
	/** When the next tick comes, or undefined for a one-shot wake that already came due. */
	nextAt: number | undefined;
	fires: number;
	due: { missed: number } | undefined;
	timer: NodeJS.Timeout | undefined;
}

/** One delivery of a due wake. */
export interface Fire {
	readonly wake: Wake;
	/** Ticks folded into this fire because the session was busy when they came. */
	readonly missed: number;
	/** Whether the wake ends with this fire. */
	readonly last: boolean;
}

// setTimeout fires at once for delays past this, so a longer wait is armed in steps.
const MAX_TIMER_MS = 2 ** 31 - 1;

export class Wakes {
	readonly #wakes = new Map<string, Wake>();
	readonly #due: Wake[] = [];
	readonly #onDue: () => void;
	#count = 0;

	constructor(onDue: () => void) {
		this.#onDue = onDue;
	}

	add(prompt: string, label: string | undefined, schedule: Schedule, fireNow: boolean): Wake {
		const delay = schedule.kind === "once" ? schedule.delayMs : schedule.intervalMs;
		const wake: Wake = { id: `w${++this.#count}`, label, prompt, schedule, nextAt: Date.now() + delay, fires: 0, due: undefined, timer: undefined };
		this.#wakes.set(wake.id, wake);
		this.#arm(wake);
		if (fireNow) this.#comeDue(wake, 0);
		return wake;
	}

	get(id: string): Wake | undefined {
		return this.#wakes.get(id);
	}

	list(): Wake[] {
		return [...this.#wakes.values()];
	}

	cancel(id: string): Wake | undefined {
		const wake = this.#wakes.get(id);
		if (wake) this.#remove(wake);
		return wake;
	}

	hasDue(): boolean {
		return this.#due.length > 0;
	}

	/** The wake that came due first, recorded as fired. A wake that ends with this fire is removed. */
	takeDue(): Fire | undefined {
		const wake = this.#due.shift();
		if (!wake?.due) return undefined;
		const { missed } = wake.due;
		wake.due = undefined;
		wake.fires++;
		const last = wake.schedule.kind === "once" || wake.fires === wake.schedule.maxFires;
		if (last) this.#remove(wake);
		return { wake, missed, last };
	}

	clear(): void {
		for (const wake of this.list()) this.#remove(wake);
	}

	#arm(wake: Wake): void {
		if (wake.nextAt === undefined) return;
		wake.timer = setTimeout(() => this.#tick(wake), Math.min(Math.max(0, wake.nextAt - Date.now()), MAX_TIMER_MS));
		wake.timer.unref();
	}

	#tick(wake: Wake): void {
		wake.timer = undefined;
		if (wake.nextAt === undefined || !this.#wakes.has(wake.id)) return;
		const now = Date.now();
		if (now < wake.nextAt) return this.#arm(wake);
		if (wake.schedule.kind === "once") {
			wake.nextAt = undefined;
			this.#comeDue(wake, 0);
		} else {
			// Ticks the process slept through count as missed too, and the cadence stays on its original grid.
			const passed = Math.floor((now - wake.nextAt) / wake.schedule.intervalMs);
			wake.nextAt += (passed + 1) * wake.schedule.intervalMs;
			this.#arm(wake);
			this.#comeDue(wake, passed);
		}
	}

	#comeDue(wake: Wake, missed: number): void {
		if (wake.due) wake.due.missed += missed + 1;
		else {
			wake.due = { missed };
			this.#due.push(wake);
		}
		this.#onDue();
	}

	#remove(wake: Wake): void {
		clearTimeout(wake.timer);
		this.#wakes.delete(wake.id);
		const index = this.#due.indexOf(wake);
		if (index !== -1) this.#due.splice(index, 1);
	}
}
