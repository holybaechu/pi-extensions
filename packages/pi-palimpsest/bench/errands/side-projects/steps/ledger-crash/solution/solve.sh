#!/bin/bash
# The November export quotes every field and groups thousands; read it with the csv module.
set -euo pipefail
python3 - <<'EOF'
from pathlib import Path

path = Path("/root/code/ledger/ledger.py")
text = path.read_text()
text = text.replace("import json\nimport sys\n", "import csv\nimport json\nimport sys\n", 1)
start, end = text.index("def parse_line(line):"), text.index("def categorize(transaction):")
text = text[:start] + '''def parse_row(row):
    date, description, amount = row
    return Transaction(date, description, Decimal(amount.replace(",", "")))


def read_export(path):
    with open(path, encoding="utf-8", newline="") as handle:
        rows = csv.reader(handle)
        header = next(rows, [])
        if not header or not header[0].lower().startswith("date"):
            raise SystemExit(f"{path}: not a bank export (header {header!r})")
        return [parse_row(row) for row in rows if row]


''' + text[end:]
path.write_text(text)
EOF
cd /root/code/ledger && python3 ledger.py summary data/2026-11.csv
