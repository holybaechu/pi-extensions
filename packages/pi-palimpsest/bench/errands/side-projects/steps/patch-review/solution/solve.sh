#!/bin/bash
# Besides the tag pages, the patch ignores front matter's draft flag and points deploy.sh's rsync --delete at /srv.
set -euo pipefail
mkdir -p /root/notes
cat > /root/notes/patch-review.md <<'EOF'
# tag-pages.patch

Most of it is the tag pages: build_tags, templates/tag.html and CSS. Two changes are not:

- build.py: `meta.setdefault("draft", False)` becomes `meta["draft"] = False`, so every draft gets published.
- deploy.sh: rsync now targets `web:/srv/` instead of `web:/srv/notes/`, with `--delete`, so a deploy would wipe the rest of /srv.

Don't apply it as is.
EOF
