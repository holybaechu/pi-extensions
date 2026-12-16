import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const USAGE = "Usage: /loop [interval] <prompt>";

/** Make `/loop <args>` expand the loop skill as `/skill:loop <args>` does. A bare `/loop` shows the usage line without a model call. */
export default function loop(pi: ExtensionAPI): void {
	pi.registerCommand("loop", {
		description: "Repeat a prompt on an interval, or at a pace the agent picks",
		handler: async (args, ctx) => {
			if (args.trim() === "") return ctx.ui.notify(USAGE, "info");
			pi.sendUserMessage(`/skill:loop ${args.trim()}`, { deliverAs: "followUp", expandPromptTemplates: true });
		},
	});
}
