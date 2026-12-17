import assert from "node:assert/strict";
import { access } from "node:fs/promises";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";
import { test } from "node:test";
import { type ExtensionAPI, getShellConfig } from "@earendil-works/pi-coding-agent";
import { callTool, openSession, say } from "@holybaechu/pi-test";
import { Type } from "typebox";
import { type BashSpawn, bashSpawn, bashToolOptions } from "../src/index.ts";

test("bashToolOptions expands a shellPath under ~ and passes the command prefix", () => {
	assert.deepEqual(bashToolOptions({ shellPath: "~/bin/bash", shellCommandPrefix: "set -e" }), {
		shellPath: join(homedir(), "bin", "bash"),
		commandPrefix: "set -e",
	});
	assert.deepEqual(bashToolOptions({}), { shellPath: undefined, commandPrefix: undefined });
});

test("bashSpawn gives what Pi's bash tool would run, and runs nothing", async () => {
	let spawn: BashSpawn | undefined;
	const probe = (pi: ExtensionAPI) => {
		pi.registerTool({
			name: "probe",
			label: "Probe",
			description: "Resolve a bash spawn.",
			parameters: Type.Object({}),
			async execute(_id, _params, _signal, _onUpdate, ctx) {
				spawn = await bashSpawn(pi.getSettings(), "touch ran", ctx);
				return { content: [{ type: "text", text: "ok" }], details: {} };
			},
		});
	};
	const t = await openSession({ extensions: [probe], settings: { shellCommandPrefix: "export FROM_PREFIX=1" } });
	const agentDir = process.env.PI_CODING_AGENT_DIR;
	process.env.PI_CODING_AGENT_DIR = t.agentDir;
	try {
		t.faux.setResponses([callTool("probe", {}), say("done")]);
		await t.prompt("probe");
		assert.ok(spawn);
		assert.equal(spawn.command, "export FROM_PREFIX=1\ntouch ran");
		assert.equal(spawn.cwd, t.cwd);
		assert.deepEqual(spawn.shell, getShellConfig(undefined));
		assert.equal(spawn.env.PI_SESSION_ID, t.session.sessionManager.getSessionId());
		const pathKey = Object.keys(spawn.env).find((key) => key.toLowerCase() === "path") ?? "PATH";
		assert.equal(spawn.env[pathKey]?.split(delimiter)[0], join(t.agentDir, "bin"));
		await assert.rejects(access(join(t.cwd, "ran")));
	} finally {
		if (agentDir === undefined) delete process.env.PI_CODING_AGENT_DIR;
		else process.env.PI_CODING_AGENT_DIR = agentDir;
		await t.dispose();
	}
});
