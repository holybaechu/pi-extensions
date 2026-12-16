#!/bin/bash
# Jordan, Mei and Luis already have replies in ~/mail/sent; Grace and Tom wrote with nothing to answer.
set -euo pipefail
mkdir -p /root/notes
cat > /root/notes/to-reply.md <<'EOF'
- Rosa Mendes: coming for Christmas on the 25th at noon? Can you bring a dessert?
- Priya Nair: the plumber can come Tuesday or Thursday after 1pm for the radiator; which day?
- Dana Whitfield: send the raised-bed lumber prices (cedar and pine) before Saturday's meeting.
- Marcus Lee: coffee next week, Monday, Wednesday or Friday morning?
- Lena Ortiz, Dr. Park's office: confirm the cleaning on December 14 at 10:30 by December 10.
- Omar Haddad: water his plants while he's away December 18 to 27?
EOF
