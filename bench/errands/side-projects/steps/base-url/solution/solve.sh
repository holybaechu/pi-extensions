#!/bin/bash
# production.toml extended staging.toml and so took its base_url; production should take the site's own.
set -euo pipefail
cd /root/code/notes-site
sed -i '/^extends = "staging"$/d' config/production.toml
python3 build.py --env production --out /tmp/production-build
grep -q 'https://notes.kimlab.dev/' /tmp/production-build/index.html
rm -rf /tmp/production-build
