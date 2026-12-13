// The command's shims, which each shell call finds first on PATH: `<name>` for sh, and `<name>.ps1`, which PowerShell
// finds before the extensionless `<name>`. Each hands every argument to the dispatcher. A standalone Pi is one
// Bun-compiled binary, whose `process.execPath` runs Pi's CLI unless `BUN_BE_BUN` makes it run the dispatcher as Bun
// does. Node ignores the variable. Only the dispatcher gets it, so a `pi` the shell runs is still Pi.
import { chmodSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

/** Writes the shims for the command `name` to a new directory, and returns it. */
export function writeShims(name: string): string {
	const dir = mkdtempSync(join(tmpdir(), "shellmode-bin-"));
	writeFileSync(join(dir, name), sh(name));
	chmodSync(join(dir, name), 0o755);
	writeFileSync(join(dir, `${name}.ps1`), ps1(name));
	return dir;
}

function sh(name: string): string {
	return `#!/bin/sh
# Shellmode: run a Pi tool from inside Pi's bash tool. See README.md.
# Git Bash would rewrite path-like arguments ("// x" becomes "/ x").
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'
# A Bun-compiled Pi runs the dispatcher only with BUN_BE_BUN set.
export BUN_BE_BUN=1
exec "$SHELLMODE_NODE" "$SHELLMODE_DISPATCHER" ${name} "$@"
`;
}

function ps1(name: string): string {
	return `# Shellmode: run a Pi tool from inside Pi's powershell tool. See README.md.
# The request goes to the dispatcher as a UTF-8 JSON file, because Windows PowerShell 5.1 drops embedded double
# quotes from native arguments.
# A [string] cast keeps a bare number such as 1.50 or 0x10 as typed, where "$_" would print 1.5 or 16.
$request = @{ command = '${name}'; argv = [string[]]$args }
$file = Join-Path ([IO.Path]::GetTempPath()) "shellmode-$([guid]::NewGuid().ToString('N')).json"
[IO.File]::WriteAllText($file, (ConvertTo-Json $request -Compress), (New-Object Text.UTF8Encoding $false))
$bunBeBun = $env:BUN_BE_BUN
$env:BUN_BE_BUN = '1'
try {
	& $env:SHELLMODE_NODE $env:SHELLMODE_DISPATCHER --request-file $file
	$code = $LASTEXITCODE
} finally {
	$env:BUN_BE_BUN = $bunBeBun
	Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
}
exit $code
`;
}
