import assert from "node:assert/strict";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { parseFrontmatter } from "@earendil-works/pi-coding-agent";
import { build, bumpPatch, convertAgent } from "../scripts/sync.ts";

const OVERLAY = join(import.meta.dirname, "..", "overlay");

function fakeUpstream(root: string, agents: Record<string, string>): string {
	const plugin = join(root, "plugins", "pstack");
	mkdirSync(join(plugin, "skills", "poteto-mode", "references"), { recursive: true });
	writeFileSync(join(plugin, "skills", "poteto-mode", "SKILL.md"), "---\nname: poteto-mode\ndescription: d\n---\n");
	writeFileSync(join(plugin, "skills", "poteto-mode", "references", "pi-tools.md"), "upstream's own mapping\n");
	mkdirSync(join(plugin, "agents"));
	for (const [name, text] of Object.entries(agents)) writeFileSync(join(plugin, "agents", name), text);
	mkdirSync(join(plugin, "hooks"));
	writeFileSync(join(plugin, "hooks", "session-start-context.md"), "You have pstack.\n");
	mkdirSync(join(plugin, "lib"));
	writeFileSync(join(plugin, "lib", "model-sheet.mjs"), "");
	writeFileSync(join(plugin, "lib", "model-sheet.d.mts"), "");
	writeFileSync(join(plugin, "models.json"), JSON.stringify({ pi: { models: { anthropic: { opus: "anthropic/o" }, openai: { opus: "openai/g" } } } }));
	for (const name of ["LICENSE", "NOTICE.md", "NOTICE-skills.md"]) writeFileSync(join(root, name), name);
	return root;
}

function withDirs(fn: (upstream: string, out: string) => void): void {
	const root = mkdtempSync(join(tmpdir(), "pi-pstack-sync-test-"));
	try {
		fn(join(root, "upstream"), join(root, "out"));
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
}

const AGENT = "---\nname: poteto-agent\ndescription: Delegate for `poteto-mode` runs.\n---\n\n# Poteto subagent\n\nRead the skill.\n";

test("an upstream agent becomes a pi-subagents agent named by its pstack: alias", () => {
	const { frontmatter, body } = parseFrontmatter<Record<string, unknown>>(convertAgent(AGENT, "poteto-agent.md"));
	assert.deepEqual(frontmatter, {
		name: "poteto-agent",
		package: "pstack",
		aliases: "pstack:poteto-agent",
		description: "Delegate for `poteto-mode` runs.",
		systemPromptMode: "append",
		inheritProjectContext: true,
		inheritGlobalContext: true,
		inheritSkills: true,
	});
	assert.equal(body.trim(), "# Poteto subagent\n\nRead the skill.");
});

test("an upstream agent field with no mapping fails the sync and names the field", () => {
	assert.throws(() => convertAgent("---\nname: a\ndescription: b\ntools: Read, Grep\n---\nx", "a.md"), /a\.md: no pi-subagents mapping for frontmatter tools/);
});

test("an upstream agent description that pi-subagents would read with escapes fails the sync", () => {
	assert.throws(() => convertAgent('---\nname: a\ndescription: say "hi"\n---\nx', "a.md"), /a\.md: the description has a quote/);
});

test("build ships upstream's skills with this package's pi-tools.md and upstream's model table", () => {
	withDirs((upstream, out) => {
		build(fakeUpstream(upstream, { "poteto-agent.md": AGENT }), OVERLAY, out);
		const tools = readFileSync(join(out, "skills", "poteto-mode", "references", "pi-tools.md"), "utf8");
		assert.doesNotMatch(tools, /upstream's own mapping|models-table/);
		assert.match(tools, /\| Alias \| `anthropic` \| `openai` \|\n\| --- \| --- \| --- \|\n\| `opus` \| `anthropic\/o` \| `openai\/g` \|/);
		assert.ok(readFileSync(join(out, "skills", "poteto-mode", "SKILL.md"), "utf8").includes("name: poteto-mode"));
		assert.match(readFileSync(join(out, "agents", "poteto-agent.md"), "utf8"), /aliases: "pstack:poteto-agent"/);
		assert.match(readFileSync(join(out, "agents", "general-purpose.md"), "utf8"), /aliases: general-purpose/);
		assert.equal(readFileSync(join(out, "vendor", "session-start-context.md"), "utf8"), "You have pstack.\n");
	});
});

test("an upstream agent that an overlay agent would replace fails the sync", () => {
	withDirs((upstream, out) => {
		const overlay = join(upstream, "..", "overlay");
		cpSync(OVERLAY, overlay, { recursive: true });
		assert.throws(() => build(fakeUpstream(upstream, { "readonly.md": AGENT }), overlay, out), /overlay\/agents\/readonly\.md would replace an upstream agent/);
	});
});

test("bumpPatch raises the patch number", () => {
	assert.equal(bumpPatch("0.1.9"), "0.1.10");
	assert.throws(() => bumpPatch("1.0.0-beta.1"));
});
