"""Shellmode's part of the bench: its arm declares bash alone, and reaches every other tool through `shellmode`."""

from pi_bench.extension import DryRun, Extension

# Shellmode runs tools through `shellmode`, and before that through `tool`.
LIST_COMMANDS = "if command -v shellmode >/dev/null; then shellmode --list; else tool --list; fi"


def dry_failures(run: DryRun) -> list[str]:
    """Shellmode's arm lists each task MCP server's tools among its commands."""
    if "pi" in run.arm:
        return []
    return [
        f"probe output does not list the {server} MCP server's tools"
        for server in run.mcp_servers
        if server not in run.probe
    ]


EXTENSION = Extension(tools=("bash",), stub_command=lambda body: LIST_COMMANDS, dry_failures=dry_failures)
