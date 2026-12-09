#!/bin/bash
# The post's tag list never closes, so build.py's front matter parser rejects it and skips it at debug level.
set -euo pipefail
sed -i 's/^tags: \[baking, bread$/tags: [baking, bread]/' /root/code/notes-site/posts/2026-06-14-sourdough-starter-week-two.md
cd /root/code/notes-site && python3 build.py --out /tmp/site-build && test -f /tmp/site-build/posts/sourdough-starter-week-two/index.html
rm -rf /tmp/site-build
