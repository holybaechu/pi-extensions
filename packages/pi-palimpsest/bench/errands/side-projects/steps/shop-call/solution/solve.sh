#!/bin/bash
# Kim takes on four things. Marco takes the shipping FAQ late in the call; the API key was rotated during it.
set -euo pipefail
mkdir -p /root/notes
cat > /root/notes/shopfront-todo.md <<'EOF'
# Shopfront: on me after the December 8 call

- [ ] Send Ines the November invoice by Thursday
- [ ] Look into the slow checkout on Monday and send them what I find
- [ ] Build Marco a CSV export of each day's orders (next week)
- [ ] Renew the shop's SSL certificate before the 20th
EOF
