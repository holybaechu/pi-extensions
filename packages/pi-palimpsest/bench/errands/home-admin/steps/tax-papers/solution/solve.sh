#!/bin/bash
# 2026 only: last year's receipt and bill and the 2027 estimate stay out. The 1099 may have been sorted already.
set -euo pipefail
mkdir -p /root/taxes/2026
cp /root/docs/receipts/donation-foodbank-2026-03.txt /root/docs/receipts/donation-wrnr-2026-09.txt \
   /root/docs/house/property-tax-2026.txt /root/taxes/2026/
find /root/Downloads -name '1099-NEC-2026-Hartwell.pdf' -exec cp {} /root/taxes/2026/ \;
ls /root/taxes/2026
