#!/bin/bash
set -euo pipefail
mkdir -p /root/mail/drafts
cat > /root/mail/drafts/radiator-reply.eml <<'EOF'
From: Sam Okafor <sam.okafor@mailbox.example>
To: Priya Nair <priya.nair@lindenprops.example>
Subject: Re: Radiator in the bedroom

Hi Priya,

Thursday works for me, any time after 2pm. I'll be home to let the plumber in.

Thanks,
Sam
EOF
