import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const USAGE = "Usage: /loop [interval] <prompt>";

/**
 * Expand `/loop <args>` into the loop skill followed by `/loop <args>`. Pi's skill expansion drops the command name, and a bare
 * prompt after the skill reads as a task to do once. A bare `/loop` shows the usage line without a model call.
 */
export default function loop(pi: ExtensionAPI): void {
	pi.registerCommand("loop", {
		description: "Repeat a prompt on an interval, or at a pace the agent picks",
		handler: async (args, ctx) => {
			if (args.trim() === "") return ctx.ui.notify(USAGE, "info");
			pi.sendUserMessage(`/skill:loop /loop ${args.trim()}`, { deliverAs: "followUp", expandPromptTemplates: true });
		},
	});
}
