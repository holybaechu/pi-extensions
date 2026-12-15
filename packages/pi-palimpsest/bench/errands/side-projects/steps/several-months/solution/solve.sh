#!/bin/bash
set -euo pipefail
python3 - <<'EOF'
from pathlib import Path

path = Path("/root/code/ledger/ledger.py")
text = path.read_text()
edits = [
    ("def summary(path):\n    transactions = read_export(path)\n",
     "def summary(*paths):\n    transactions = [t for path in paths for t in read_export(path)]\n"),
    ("        summary(args[0])\n", "        summary(*args)\n"),
]
for old, new in edits:
    assert text.count(old) == 1, old
    text = text.replace(old, new)
path.write_text(text)
EOF
cd /root/code/ledger && python3 ledger.py summary data/2026-09.csv data/2026-10.csv
