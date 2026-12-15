#!/bin/bash
set -euo pipefail
cd /root/code/ledger
sed -i 's/calc_tax/compute_tax/g' ledger.py README.md
mkdir -p /root/notes
python3 ledger.py summary data/2026-10.csv | awk '/^tax reserve/ { print $3 }' > /root/notes/tax-october.txt
