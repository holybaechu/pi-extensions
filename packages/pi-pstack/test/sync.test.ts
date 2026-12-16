import assert from "node:assert/strict";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { parseFrontmatter } from "@earendil-works/pi-coding-agent";
import { build, bumpPatch, convertAgent, parseCursorModel } from "../scripts/sync.ts";

const OVERLAY = join(import.meta.dirname, "..", "overlay");

function fakePlugin(root: string, agents: Record<string, string>): string {
	const skill = (name: string) => {
		mkdirSync(join(root, "skills", name, "references"), { recursive: true });
		writeFileSync(join(root, "skills", name, "SKILL.md"), `---\nname: ${name}\ndescription: d\n---\n`);
	};
	skill("poteto-mode");
	skill("make-bot-ui");
	mkdirSync(join(root, "agents"));
	for (const [name, text] of Object.entries(agents)) writeFileSync(join(root, "agents", name), text);
	mkdirSync(join(root, "docs", "guide"), { recursive: true });
	writeFileSync(join(root, "docs", "guide", "01-setup.md"), "setup");
	writeFileSync(join(root, "LICENSE"), "MIT");
	return root;
}

function withDirs(fn: (plugin: string, out: string) => void): void {
	const root = mkdtempSync(join(tmpdir(), "pi-pstack-sync-test-"));
	try {
		fn(join(root, "pstack"), join(root, "out"));
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
}

const AGENT = "---\nname: poteto-agent\ndescription: Delegate for `poteto-mode` runs.\nis_background: true\nmodel: claude-opus-5-5-xhigh-fast\n---\n\n# Poteto subagent\n\nRead the skill.\n";

test("a Cursor agent becomes a pi-subagents agent with its model, effort and background default, and poteto-agent's longer timeout", () => {
	const { frontmatter, body } = parseFrontmatter<Record<string, unknown>>(convertAgent(AGENT, "poteto-agent.md"));
	assert.deepEqual(frontmatter, {
		name: "poteto-agent",
		package: "pstack",
		description: "Delegate for `poteto-mode` runs.",
		model: "claude-opus-5-5",
		thinking: "xhigh",
		async: true,
		systemPromptMode: "append",
		inheritProjectContext: true,
		inheritGlobalContext: true,
		inheritSkills: true,
		timeoutMs: 14400000,
	});
	assert.equal(body.trim(), "# Poteto subagent\n\nRead the skill.");
});

test("a Cursor model slug splits into the model id and its effort, without the fast tier", () => {
	assert.deepEqual(parseCursorModel("claude-opus-5-5-high-fast"), { model: "claude-opus-5-5", thinking: "high" });
	assert.deepEqual(parseCursorModel("gemini-4-neon-xhigh"), { model: "gemini-4-neon", thinking: "xhigh" });
	assert.deepEqual(parseCursorModel("composer-2"), { model: "composer-2" });
});

test("an agent field with no mapping fails the sync and names the field", () => {
	assert.throws(() => convertAgent("---\nname: a\ndescription: b\ntools: Read, Grep\n---\nx", "a.md"), /a\.md: no pi-subagents mapping for frontmatter tools/);
});

test("an agent description that pi-subagents would read with escapes fails the sync", () => {
	assert.throws(() => convertAgent('---\nname: a\ndescription: say "hi"\n---\nx', "a.md"), /a\.md: the description has a quote/);
});

test("build ships the plugin's skills with this package's pi-tools.md, its docs, agents and license, and skips Cursor-only skills", () => {
	withDirs((plugin, out) => {
		build(fakePlugin(plugin, { "poteto-agent.md": AGENT }), OVERLAY, out);
		assert.match(readFileSync(join(out, "skills", "poteto-mode", "references", "pi-tools.md"), "utf8"), /^# Pi tool mapping for pstack/);
		assert.ok(existsSync(join(out, "skills", "poteto-mode", "SKILL.md")));
		assert.ok(!existsSync(join(out, "skills", "make-bot-ui")));
		assert.equal(readFileSync(join(out, "docs", "guide", "01-setup.md"), "utf8"), "setup");
		assert.match(readFileSync(join(out, "agents", "poteto-agent.md"), "utf8"), /package: "pstack"/);
		assert.equal(readFileSync(join(out, "vendor", "LICENSE"), "utf8"), "MIT");
	});
});

test("bumpPatch raises the patch number", () => {
	assert.equal(bumpPatch("0.1.9"), "0.1.10");
	assert.throws(() => bumpPatch("1.0.0-beta.1"));
});
