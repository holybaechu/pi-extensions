# Windows

Pi uses Git Bash by default on Windows. **If Git Bash isn't installed, select PowerShell explicitly.** Pi doesn't switch automatically.

```bash
pi --tools +powershell,-bash   # PowerShell instead of bash
pi --tools +powershell         # both
```

For a permanent switch, add this to `~/.pi/agent/settings.json`:

```json
{ "defaultTools": ["-bash", "+powershell"] }
```

Pi prefers PowerShell 7 and falls back to Windows PowerShell 5.1.

## Git Bash

- Shellmode runs each command from a script file, because Git Bash halves backslashes in a `-c` argument and cuts it near 8K characters.
- `shellmode` turns off Git Bash's path rewriting, so arguments such as `"// header"` and `/d/x` arrive as typed.
- WSL's `bash.exe` cannot run `shellmode`, because WSL passes none of Shellmode's environment variables into Linux.

## PowerShell

- PowerShell 7 prints plain text, without ANSI escape codes.
- `shellmode`'s exit code is in `$LASTEXITCODE`.
- A command over 32,767 characters fails with `spawn ENAMETOOLONG`.
- In Windows PowerShell 5.1, a `Start-Job` job starts in `Documents`. Begin its script block with `Set-Location -LiteralPath $using:PWD`.
