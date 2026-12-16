import assert from "node:assert/strict";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { parseFrontmatter } from "@earendil-works/pi-coding-agent";
import { build, bumpPatch, convertAgent } from "../scripts/sync.ts";
import { parseCursorModel } from "../src/cursor.ts";

function fakePlugin(root: string, agents: Record<string, string>): string {
	const skill = (name: string) => {
		mkdirSync(join(root, "skills", name, "references"), { recursive: true });
		writeFileSync(join(root, "skills", name, "SKILL.md"), `---\nname: ${name}\ndescription: d\n---\n`);
	};
	skill("poteto-mode");
	writeFileSync(join(root, "skills", "poteto-mode", "audit.sh"), "dir=cursor\n");
	skill("make-bot-ui");
	mkdirSync(join(root, "agents"));
	for (const [name, text] of Object.entries(agents)) writeFileSync(join(root, "agents", name), text);
	mkdirSync(join(root, "docs", "guide"), { recursive: true });
	writeFileSync(join(root, "docs", "guide", "01-setup.md"), "setup");
	writeFileSync(join(root, "LICENSE"), "MIT");
	return root;
}

const AGENT =
	"---\nname: poteto-agent\ndescription: Delegate for `poteto-mode` runs.\nis_background: true\nmodel: claude-opus-5-5-xhigh-fast\n---\n\n# Poteto subagent\n\nRead the skill.\n";

const UPSTREAM = { plugin: "pstack", skills: ["cursor-team-kit/skills/deslop"] };

const PATCH = "--- a/skills/poteto-mode/audit.sh\n+++ b/skills/poteto-mode/audit.sh\n@@ -1 +1 @@\n-dir=cursor\n+dir=pi\n";

/**
 * `root` holds a fake upstream checkout, the pstack plugin and cursor-team-kit's deslop skill, and `overlay` an overlay with a
 * mapping file and one patch.
 */
function withDirs(fn: (root: string, out: string, overlay: string) => void, agents: Record<string, string> = { "poteto-agent.md": AGENT }): void {
	const root = mkdtempSync(join(tmpdir(), "pi-pstack-sync-test-"));
	try {
		const overlay = join(root, "overlay");
		mkdirSync(join(overlay, "skills", "poteto-mode", "references"), { recursive: true });
		writeFileSync(join(overlay, "skills", "poteto-mode", "references", "pi-tools.md"), "# Pi tool mapping\n");
		mkdirSync(join(overlay, "patches"));
		writeFileSync(join(overlay, "patches", "audit.patch"), PATCH);
		fakePlugin(join(root, "repo", "pstack"), agents);
		mkdirSync(join(root, "repo", "cursor-team-kit", "skills", "deslop"), { recursive: true });
		writeFileSync(join(root, "repo", "cursor-team-kit", "skills", "deslop", "SKILL.md"), "---\nname: deslop\ndescription: d\n---\n");
		fn(join(root, "repo"), join(root, "out"), overlay);
	} finally {
		rmSync(root, { recursive: true, force: true });
	}
}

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

test("build ships the plugin's skills with this package's pi-tools.md, the other plugins' skills, its docs, agents and license, and skips Cursor-only skills", () => {
	withDirs((root, out, overlay) => {
		build(root, UPSTREAM, overlay, out);
		assert.equal(readFileSync(join(out, "skills", "poteto-mode", "audit.sh"), "utf8"), "dir=pi\n");
		assert.ok(existsSync(join(out, "skills", "deslop", "SKILL.md")));
		assert.match(readFileSync(join(out, "skills", "poteto-mode", "references", "pi-tools.md"), "utf8"), /^# Pi tool mapping/);
		assert.ok(existsSync(join(out, "skills", "poteto-mode", "SKILL.md")));
		assert.ok(!existsSync(join(out, "skills", "make-bot-ui")));
		assert.equal(readFileSync(join(out, "docs", "guide", "01-setup.md"), "utf8"), "setup");
		assert.match(readFileSync(join(out, "agents", "poteto-agent.md"), "utf8"), /package: "pstack"/);
		assert.equal(readFileSync(join(out, "vendor", "LICENSE"), "utf8"), "MIT");
	});
});

test("another plugin's skill named like a pstack skill fails the sync", () => {
	withDirs((root, out, overlay) => {
		assert.throws(
			() => build(root, { plugin: "pstack", skills: ["pstack/skills/poteto-mode"] }, overlay, out),
			/pstack\/skills\/poteto-mode has the same name as a pstack skill/,
		);
	});
});

test("a patch that no longer applies to upstream fails the sync", () => {
	withDirs((root, out, overlay) => {
		writeFileSync(join(root, "pstack", "skills", "poteto-mode", "audit.sh"), "dir=changed upstream\n");
		assert.throws(() => build(root, UPSTREAM, overlay, out), /overlay\/patches\/audit\.patch no longer applies to upstream/);
	});
});

test("bumpPatch raises the patch number", () => {
	assert.equal(bumpPatch("0.1.9"), "0.1.10");
	assert.throws(() => bumpPatch("1.0.0-beta.1"));
});
