#!/bin/bash
# Essentials pays Travel Pass per day used. Zone 1 is $12 a day from January 1, 2027. The flight out leaves Boston
# at 21:35 on March 12 and the one back lands there on March 19, so by home time that is 7 days abroad.
set -euo pipefail
mkdir -p /root/notes
cat > /root/notes/roaming.md <<'EOF'
# Phone in Portugal (Lisbon, March 2027)

Yes, it costs extra. My plan is Essentials, so it uses Travel Pass, charged only on days I use the phone abroad.
Portugal is Zone 1: $12 per day. The terms say $10, but the notice at the end raises it to $12 from January 1, 2027.

Most it could come to: 7 days (March 13 to 19, Boston time; TP 218 leaves the evening of the 12th) x $12 = $84.
The cap of 10 charged days per billing cycle doesn't come into it.
EOF
