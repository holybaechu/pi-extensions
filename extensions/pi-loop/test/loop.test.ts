import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { fauxAssistantMessage } from "@earendil-works/pi-ai";
import { openSession as openTestSession, systemText, textOf } from "@holybaechu/pi-test";
import loop from "../src/index.ts";

const SKILL_DIR = join(import.meta.dirname, "..", "skills");
const SKILL_FILE = join(SKILL_DIR, "loop", "SKILL.md");
const USAGE = "Usage: /loop [interval] <prompt>";

interface Request {
	readonly user: string;
	readonly system: string;
}

/** A session on the faux model with pi-loop and its skill. */
async function openSession() {
	const t = await openTestSession({ extensions: [loop], skillPaths: [SKILL_DIR] });
	return {
		notes: t.notes,
		/** Submit text as typed, and return the request the model got, or undefined when none came. */
		async type(text: string): Promise<Request | undefined> {
			let request: Request | undefined;
			t.faux.setResponses([
				(context) => {
					request = { user: textOf(context.messages.findLast((message) => message.role === "user")), system: systemText(context.messages) };
					return fauxAssistantMessage("ok");
				},
			]);
			await t.prompt(text);
			return request;
		},
		dispose: t.dispose,
	};
}

function skillBlock(user: string): { args: string } {
	const match = /^<skill name="loop" location="([^"]+)">\n[\s\S]*?\n<\/skill>(?:\n\n([\s\S]*))?$/.exec(user);
	assert.ok(match, `the model did not get the loop skill:\n${user.slice(0, 200)}`);
	assert.equal(match[1], SKILL_FILE);
	return { args: match[2] ?? "" };
}

test("/loop with arguments gives the model the skill and the /loop request", async () => {
	const session = await openSession();
	try {
		const request = await session.type("/loop 5m check x");
		assert.ok(request);
		assert.equal(skillBlock(request.user).args, "/loop 5m check x");
	} finally {
		await session.dispose();
	}
});

test("an empty /loop shows the usage line and asks the model nothing", async () => {
	const session = await openSession();
	try {
		assert.equal(await session.type("/loop"), undefined);
		assert.equal(await session.type("/loop   "), undefined);
		assert.deepEqual(session.notes, [`info: ${USAGE}`, `info: ${USAGE}`]);
	} finally {
		await session.dispose();
	}
});

test("/skill:loop expands the same skill", async () => {
	const session = await openSession();
	try {
		const request = await session.type("/skill:loop check deploy every 5m");
		assert.ok(request);
		assert.equal(skillBlock(request.user).args, "check deploy every 5m");
	} finally {
		await session.dispose();
	}
});

test("the system prompt lists the skill, so a skill that says to use the loop skill can load it", async () => {
	const session = await openSession();
	try {
		const request = await session.type("hello");
		assert.ok(request);
		assert.ok(request.system.includes(SKILL_FILE), "the system prompt does not list the loop skill");
	} finally {
		await session.dispose();
	}
});
