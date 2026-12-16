import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const USAGE = "Usage: /loop [interval] <prompt>";
const BARE_LOOP = /^\/loop(?:\s+([\s\S]*))?$/;

/** Make `/loop <args>` expand the loop skill as `/skill:loop <args>` does. A bare `/loop` shows the usage line without a model call. */
export default function loop(pi: ExtensionAPI): void {
	pi.registerCommand("loop", {
		description: "Repeat a prompt on an interval, or at a pace the agent picks",
		handler: async (args, ctx) => {
			if (args.trim() === "") return ctx.ui.notify(USAGE, "info");
			pi.sendUserMessage(`/skill:loop ${args.trim()}`, { deliverAs: "followUp", expandPromptTemplates: true });
		},
	});
	// When another extension also registers `/loop`, Pi renames both to `/loop:1` and `/loop:2`, and bare `/loop` reaches the input event instead.
	pi.on("input", (event, ctx) => {
		const match = BARE_LOOP.exec(event.text);
		if (!match) return undefined;
		const args = match[1]?.trim() ?? "";
		if (args !== "") return { action: "transform", text: `/skill:loop ${args}` };
		ctx.ui.notify(USAGE, "info");
		return { action: "handled" };
	});
}
