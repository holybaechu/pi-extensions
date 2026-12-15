#!/bin/bash
# Peril 12 covers water from a household appliance in another unit; Endorsement HO-WD-04 makes the deductible $1,000.
set -euo pipefail
mkdir -p /root/notes
cat > /root/notes/insurance.md <<'EOF'
# Water from upstairs: renters policy RP-2026-448203

Covered. Peril 12 covers accidental discharge of water from a household appliance, including one in another unit
of the building, so the laptop and the rug fall under Coverage C (personal property, replacement cost, $30,000).

Deductible: $1,000. The declarations say $500 for all perils, but Endorsement HO-WD-04 replaces it with $1,000 for
any loss caused by water.
EOF
