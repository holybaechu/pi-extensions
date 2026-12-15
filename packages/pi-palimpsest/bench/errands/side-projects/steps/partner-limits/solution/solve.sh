#!/bin/bash
# The tier table predates two changelog entries: burst 45 -> 90 (2026-08-19), daily cap 240,000 -> 180,000 (2026-10-07).
set -euo pipefail
mkdir -p /root/notes
printf 'per minute: 750\nburst: 90\ndaily cap: 180000\n' > /root/notes/partner-limits.txt
