import { readFileSync } from "node:fs";
const { renderView } = await import("file:///C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/src/render.ts");
const t = readFileSync(process.argv[2], "utf8");
const v = renderView(t);
console.log(v === undefined ? "NO VIEW" : v.slice(0, 1500));
