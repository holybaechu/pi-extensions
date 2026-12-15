#!/bin/bash
# The six charges with the same amount every month; the newspaper went from 12.00 to 14.00 in November.
set -euo pipefail
mkdir -p /root/notes
cat > /root/notes/subscriptions.csv <<'EOF'
name,monthly
Streamflix,15.49
Spotify,11.99
iCloud storage,2.99
CityFit gym,39.00
The Daily Courier,14.00
Patreon,5.00
EOF
