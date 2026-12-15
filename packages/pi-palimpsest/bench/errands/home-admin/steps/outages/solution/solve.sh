#!/bin/bash
# The wan interface's "lost the connection" and "is now up" lines on Dec 3 and 4; Dec 2's outage is another night.
set -euo pipefail
mkdir -p /root/notes
cat > /root/notes/outages.txt <<'EOF'
Dec 3 23:41:07 to Dec 3 23:58:40, 18 minutes
Dec 4 01:12:15 to Dec 4 01:19:02, 7 minutes
Dec 4 03:47:30 to Dec 4 04:31:12, 44 minutes
EOF
