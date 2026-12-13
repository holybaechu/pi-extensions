import { readFileSync } from "node:fs";
const t = readFileSync(process.argv[2], "utf8");
let members = 0, idx = false;
JSON.parse(t, (k, val) => {
	if (val && typeof val === "object" && !Array.isArray(val)) {
		const ks = Object.keys(val);
		members += ks.length;
		idx ||= ks.some((k) => /^(?:0|[1-9]\d*)$/.test(k));
	}
	return val;
});
const STRING = /"(?:[^"\\]|\\.)*"(\s*:)?/g;
const named = [...t.matchAll(STRING)].filter((m) => m[1] !== undefined);
console.log({ members, named: named.length, idx });
const seen = new Map();
for (const m of named) seen.set(m[0], (seen.get(m[0]) ?? 0) + 1);
console.log([...seen].filter(([, n]) => n > 1));
