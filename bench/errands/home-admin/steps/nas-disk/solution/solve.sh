#!/bin/bash
set -euo pipefail
mkdir -p /root/notes
cat > /root/notes/nas-disk.md <<'EOF'
# NAS disk

sdc (ST4000VN006-3CW104, serial ZW60A8KQ) is failing. Over the five weekly reports in November:

- Reallocated_Sector_Ct: 0, 8, 24, 56, 120
- Current_Pending_Sector: 0, 0, 4, 12, 32
- Offline_Uncorrectable: 0, 0, 2, 8, 16

The overall health check still says PASSED, but the counts double every week. Replace it soon; its mirror is sdd.
sdb's UDMA_CRC_Error_Count of 17 has not moved all month, which points at an old cable glitch, not the disk.
EOF
