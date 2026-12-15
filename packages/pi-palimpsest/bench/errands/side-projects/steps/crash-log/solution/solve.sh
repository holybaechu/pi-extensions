#!/bin/bash
set -euo pipefail
log=/root/code/shopfront-api/logs/crash-2026-11-28.log
line=$(grep -o 'orders.py", line [0-9]*, in refund_amount' "$log" | head -1 | grep -o 'line [0-9]*' | cut -d' ' -f2)
mkdir -p /root/notes
cat > /root/notes/api-crash.md <<EOF
# API 500 on 2026-11-28

The refund of ord_4127 failed in api/handlers/orders.py, line $line, in refund_amount:
\`order["currency"]\` raised KeyError because ord_4127 was imported from the old shop and has no currency.

The second traceback, the AttributeError in api/errors.py render, is the error report failing while it
handled the first one: the order reference it reads has no customer attribute.
EOF
