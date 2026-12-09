#!/bin/bash
# Groceries are four merchants on both accounts; FRESHMART FUEL is the gas station; the card's Return is a refund.
set -euo pipefail
mkdir -p /root/notes
python3 - <<'EOF'
import csv
from decimal import Decimal

grocers = ("FRESHMART #212", "GREEN BASKET CO-OP", "LIDL 0442", "MARKET ON MAIN")
total = Decimal("0")
with open("/root/finance/card-2026-11.csv", newline="") as handle:
    total -= sum((Decimal(row["Amount"]) for row in csv.DictReader(handle) if row["Description"] in grocers),
                 Decimal("0"))
with open("/root/finance/checking-2026-11.csv", newline="") as handle:
    total += sum((Decimal(row["Debit"] or "0") for row in csv.DictReader(handle)
                  if row["Description"].removeprefix("DEBIT CARD PURCHASE ") in grocers), Decimal("0"))
with open("/root/notes/groceries-nov.txt", "w") as out:
    out.write(f"Groceries in November: ${total}\n")
EOF
