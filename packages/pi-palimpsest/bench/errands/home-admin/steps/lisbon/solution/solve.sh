#!/bin/bash
set -euo pipefail
cat > /root/trips/lisbon/itinerary.md <<'EOF'
# Lisbon, March 12 to 19, 2027

| when | what | confirmation |
|---|---|---|
| Thu Mar 12, 21:35 | Fly Boston to Lisbon, TAP TP 218 (lands Fri 09:20) | Q7XK2M |
| Fri Mar 13 to Thu Mar 19 | Hotel Lumen, Alfama, six nights, breakfast included | LMN-55821 |
| Sat Mar 14, 20:00 | Dinner at Taberna do Mar, table for two under Okafor | |
| Mon Mar 16, 9:00 to 18:00 | Sintra Hills Tours day trip, pickup at the hotel | SH-20931 |
| Thu Mar 19, 17:10 | Fly Lisbon to Boston, TAP TP 217 (lands 19:30) | Q7XK2M |
EOF
