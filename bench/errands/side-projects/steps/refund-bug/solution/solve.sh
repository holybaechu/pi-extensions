#!/bin/bash
# refund_amount took one unit's price per line; _line_total already multiplies by the quantity.
set -euo pipefail
python3 - <<'EOF'
from pathlib import Path

path = Path("/root/code/shopfront-api/api/handlers/orders.py")
text = path.read_text()
old = '        total += Decimal(line["unit_price"]) - Decimal(line.get("discount", "0"))\n'
assert text.count(old) == 1
path.write_text(text.replace(old, "        total += _line_total(line)\n"))
EOF
